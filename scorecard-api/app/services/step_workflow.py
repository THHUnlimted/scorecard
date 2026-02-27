"""Step workflow state machine using the transitions library.

Server-side source of truth for path step lifecycle.  Every state
transition creates an append-only audit record in the same DB
transaction.

Follows the exact pattern from app/services/workflow.py (dispute
state machine): temporary Machine, validate, apply, audit, hooks.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from sqlalchemy.orm import Session
from transitions import Machine, MachineError

from app.models.audit import ActorType
from app.models.path import CreditPath, PathStep, PathStepTransition, StepStatus
from app.services.path_service import validate_step_dependencies
from app.utils import enum_val

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Canonical step states and transitions
# ---------------------------------------------------------------------------

STEP_STATES = [s.value for s in StepStatus]

STEP_TRANSITIONS = [
    {"trigger": "unlock", "source": "locked", "dest": "available"},
    {"trigger": "start", "source": "available", "dest": "in_progress"},
    {"trigger": "complete", "source": "in_progress", "dest": "completed"},
    {"trigger": "fail", "source": "in_progress", "dest": "failed"},
    {"trigger": "skip", "source": "available", "dest": "skipped"},
    {"trigger": "skip", "source": "locked", "dest": "skipped"},
]

# Triggers that only the system may invoke
SYSTEM_ONLY_TRIGGERS = frozenset({"unlock"})


class StepWorkflowError(Exception):
    """Raised when a step workflow transition fails."""

    def __init__(self, message: str, error_code: str = "STEP_WORKFLOW_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


# ---------------------------------------------------------------------------
# Hook registry for extensible callbacks on step transitions
# ---------------------------------------------------------------------------

_step_transition_hooks: dict[tuple[str, str], list[Callable]] = {}


def register_step_transition_hook(
    from_status: str,
    to_status: str,
    callback: Callable[[PathStep, Session, dict], None],
) -> None:
    """Register a callback for a specific step status transition."""
    key = (from_status, to_status)
    _step_transition_hooks.setdefault(key, []).append(callback)


def _fire_step_hooks(
    from_status: str,
    to_status: str,
    step: PathStep,
    db: Session,
    metadata: dict,
) -> None:
    """Fire registered hooks for a step transition."""
    key = (from_status, to_status)
    for hook in _step_transition_hooks.get(key, []):
        try:
            hook(step, db, metadata)
        except Exception:
            logger.exception(
                "Step hook failed for %s → %s on step %s",
                from_status,
                to_status,
                step.id,
            )


# ---------------------------------------------------------------------------
# Workflow service
# ---------------------------------------------------------------------------


class StepWorkflowService:
    """Manages path step state transitions with audit logging.

    Uses the transitions library to enforce the canonical state machine.
    Every transition is logged as an append-only PathStepTransition
    record in the same DB transaction.
    """

    def get_allowed_triggers(self, current_status: str) -> list[str]:
        """Return the trigger names available from a given status."""
        allowed = []
        for t in STEP_TRANSITIONS:
            if t["source"] == current_status:
                allowed.append(t["trigger"])
        return allowed

    def apply_transition(
        self,
        step: PathStep,
        trigger: str,
        actor_type: ActorType,
        actor_id: str,
        db: Session,
        metadata: dict[str, Any] | None = None,
        auto_unlock: bool = True,
    ) -> PathStepTransition:
        """Apply a state transition to a path step.

        Validates the transition, updates step status, creates audit
        record, fires hooks, and optionally unlocks downstream steps.

        Raises StepWorkflowError if the transition is invalid.
        """
        # Reject system-only triggers from user actors
        if trigger in SYSTEM_ONLY_TRIGGERS and actor_type == ActorType.USER:
            raise StepWorkflowError(
                f"Trigger '{trigger}' is system-only and cannot be invoked by users",
                error_code="SYSTEM_ONLY_TRIGGER",
            )

        from_status = enum_val(step.status)

        # Build a temporary Machine to validate + execute the transition
        machine = Machine(
            states=STEP_STATES,
            transitions=STEP_TRANSITIONS,
            initial=from_status,
            auto_transitions=False,
            send_event=False,
        )

        trigger_fn = getattr(machine, trigger, None)
        if trigger_fn is None or not callable(trigger_fn):
            raise StepWorkflowError(
                f"Unknown trigger '{trigger}'",
                error_code="UNKNOWN_TRIGGER",
            )

        try:
            trigger_fn()
        except MachineError as exc:
            raise StepWorkflowError(
                f"Transition '{trigger}' not allowed from status '{from_status}'",
                error_code="INVALID_TRANSITION",
            ) from exc

        to_status = machine.state

        # Update the step
        step.status = to_status
        if to_status == StepStatus.COMPLETED.value:
            step.completed_at = datetime.now(timezone.utc)

        # Create append-only audit record
        transition_metadata = metadata or {}
        transition_record = PathStepTransition(
            id=uuid.uuid4(),
            step_id=step.id,
            user_id=step.user_id,
            from_status=from_status,
            to_status=to_status,
            trigger=trigger,
            actor_type=actor_type.value if hasattr(actor_type, "value") else actor_type,
            actor_id=actor_id,
            metadata_=transition_metadata,
        )

        db.add(transition_record)
        db.flush()

        # Fire registered hooks
        _fire_step_hooks(from_status, to_status, step, db, transition_metadata)

        # Auto-unlock downstream steps after completion/skip
        if auto_unlock and to_status in (
            StepStatus.COMPLETED.value,
            StepStatus.SKIPPED.value,
        ):
            self.update_step_availability(step.path_id, db)

        logger.info(
            "Step transition: step=%s %s → %s (trigger=%s, actor=%s/%s)",
            step.id,
            from_status,
            to_status,
            trigger,
            actor_type.value if hasattr(actor_type, "value") else actor_type,
            actor_id,
        )

        return transition_record

    def update_step_availability(self, path_id: str, db: Session) -> int:
        """Unlock steps whose dependencies are all completed/skipped.

        Single-pass O(n) algorithm over the path's steps.
        Returns the count of newly unlocked steps.
        """
        steps = (
            db.query(PathStep)
            .filter(PathStep.path_id == path_id)
            .all()
        )

        # Build a status lookup by step ID
        status_map = {s.id: enum_val(s.status) for s in steps}

        unlocked_count = 0
        for step in steps:
            if enum_val(step.status) != StepStatus.LOCKED.value:
                continue

            deps = step.depends_on or []
            if not deps:
                # No dependencies — should be available
                self.apply_transition(
                    step=step,
                    trigger="unlock",
                    actor_type=ActorType.SYSTEM,
                    actor_id="system:dependency_resolver",
                    db=db,
                    metadata={"reason": "no_dependencies"},
                    auto_unlock=False,  # Prevent recursion
                )
                unlocked_count += 1
                status_map[step.id] = StepStatus.AVAILABLE.value
                continue

            # Check if all dependencies are completed or skipped
            all_satisfied = all(
                status_map.get(dep_id) in (
                    StepStatus.COMPLETED.value,
                    StepStatus.SKIPPED.value,
                )
                for dep_id in deps
            )

            if all_satisfied:
                self.apply_transition(
                    step=step,
                    trigger="unlock",
                    actor_type=ActorType.SYSTEM,
                    actor_id="system:dependency_resolver",
                    db=db,
                    metadata={"reason": "all_dependencies_satisfied"},
                    auto_unlock=False,  # Prevent recursion
                )
                unlocked_count += 1
                status_map[step.id] = StepStatus.AVAILABLE.value

        return unlocked_count

    def get_transition_history(
        self, step_id: str, db: Session
    ) -> list[PathStepTransition]:
        """Return the full append-only transition history for a step."""
        return (
            db.query(PathStepTransition)
            .filter(PathStepTransition.step_id == step_id)
            .order_by(PathStepTransition.created_at.asc())
            .all()
        )

    def get_contingency_options(self, step: PathStep) -> list[dict] | None:
        """Extract contingency options from step action_params."""
        if not step.action_params:
            return None
        contingencies = step.action_params.get("contingency")
        if not contingencies:
            return None
        if isinstance(contingencies, list):
            return contingencies
        return None

    def apply_contingency(
        self,
        step: PathStep,
        contingency_id: str,
        user_id: str,
        db: Session,
    ) -> list[PathStep]:
        """Apply a contingency option to a failed step.

        Inserts new adjusted step(s) into the path after the failed step,
        revalidates DAG, and updates step ordering.

        Returns the updated step list.
        """
        contingencies = self.get_contingency_options(step)
        if not contingencies:
            raise StepWorkflowError(
                "No contingency options available for this step",
                error_code="NO_CONTINGENCIES",
            )

        chosen = next(
            (c for c in contingencies if c.get("id") == contingency_id),
            None,
        )
        if chosen is None:
            raise StepWorkflowError(
                f"Contingency '{contingency_id}' not found",
                error_code="CONTINGENCY_NOT_FOUND",
            )

        from app.models.base import generate_uuid

        # Insert a new step after the failed step
        new_step = PathStep(
            id=generate_uuid(),
            user_id=user_id,
            path_id=step.path_id,
            step_order=step.step_order + 1,
            title=chosen.get("title", f"Alternative for: {step.title}"),
            description=chosen.get("description", ""),
            action_type=chosen.get("action_type", step.action_type),
            action_params=chosen.get("action_params"),
            estimated_duration_days=chosen.get("estimated_duration_days", step.estimated_duration_days),
            estimated_score_impact_low=chosen.get("estimated_score_impact_low", 0),
            estimated_score_impact_high=chosen.get("estimated_score_impact_high", 0),
            depends_on=None,
            status=StepStatus.AVAILABLE.value,
            verification_type=chosen.get("verification_type"),
            compliance_status=step.compliance_status,
        )

        # Shift step_order for all subsequent steps
        subsequent_steps = (
            db.query(PathStep)
            .filter(
                PathStep.path_id == step.path_id,
                PathStep.step_order > step.step_order,
                PathStep.id != new_step.id,
            )
            .order_by(PathStep.step_order)
            .all()
        )
        for s in subsequent_steps:
            s.step_order += 1

        db.add(new_step)
        db.flush()

        # Validate the DAG is still valid
        all_steps = (
            db.query(PathStep)
            .filter(PathStep.path_id == step.path_id)
            .order_by(PathStep.step_order)
            .all()
        )

        # Build validation format
        step_dicts = []
        for s in all_steps:
            step_dicts.append({
                "step_order": s.step_order,
                "depends_on": s.depends_on or [],
            })

        dag_valid, dag_err = validate_step_dependencies(step_dicts)
        if not dag_valid:
            raise StepWorkflowError(
                f"Contingency would create invalid DAG: {dag_err}",
                error_code="INVALID_DAG",
            )

        return all_steps

    def carry_over_progress(
        self,
        path_id: str,
        user_id: str,
        db: Session,
    ) -> int:
        """Carry over completed steps from other paths.

        When a path is activated, check the user's other paths for
        completed steps with matching identity tuples:
        (action_type, action_params.account_reference, action_params.target_criteria)

        Returns the count of steps marked as completed via carry-over.
        """
        # Get steps in the target path
        target_steps = (
            db.query(PathStep)
            .filter(PathStep.path_id == path_id, PathStep.user_id == user_id)
            .all()
        )

        # Get completed steps from other paths
        completed_steps = (
            db.query(PathStep)
            .filter(
                PathStep.user_id == user_id,
                PathStep.path_id != path_id,
                PathStep.status == StepStatus.COMPLETED.value,
            )
            .all()
        )

        if not completed_steps:
            return 0

        # Build identity index from completed steps
        def _step_identity(s: PathStep) -> tuple:
            params = s.action_params or {}
            return (
                enum_val(s.action_type),
                params.get("account_reference"),
                str(params.get("target_criteria")),
            )

        completed_identities = {_step_identity(s) for s in completed_steps}

        carried = 0
        for step in target_steps:
            current = enum_val(step.status)
            if current in (StepStatus.COMPLETED.value, StepStatus.SKIPPED.value):
                continue

            identity = _step_identity(step)
            if identity in completed_identities:
                # Mark as completed via carry-over
                step.status = StepStatus.COMPLETED.value
                step.completed_at = datetime.now(timezone.utc)
                step.verification_notes = "Carried over from another path"

                # Create audit record
                transition_record = PathStepTransition(
                    id=uuid.uuid4(),
                    step_id=step.id,
                    user_id=user_id,
                    from_status=current,
                    to_status=StepStatus.COMPLETED.value,
                    trigger="carry_over",
                    actor_type=ActorType.SYSTEM.value,
                    actor_id="system:cross_path_carry_over",
                    metadata_={"reason": "matching_step_completed_in_another_path"},
                )
                db.add(transition_record)
                carried += 1

        if carried > 0:
            db.flush()
            self.update_step_availability(path_id, db)

        return carried

    def get_path_progress(self, path_id: str, user_id: str, db: Session) -> dict:
        """Calculate progress statistics for a path."""
        steps = (
            db.query(PathStep)
            .filter(PathStep.path_id == path_id, PathStep.user_id == user_id)
            .all()
        )

        counts = {
            "total_steps": len(steps),
            "completed": 0,
            "in_progress": 0,
            "failed": 0,
            "skipped": 0,
            "locked": 0,
            "available": 0,
            "pending": 0,
        }

        for step in steps:
            status = enum_val(step.status)
            if status in counts:
                counts[status] += 1

        total = counts["total_steps"]
        done = counts["completed"] + counts["skipped"]
        counts["percent_complete"] = round((done / total * 100) if total > 0 else 0, 1)

        return counts
