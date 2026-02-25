"""Dispute workflow state machine using the transitions library.

Server-side source of truth for dispute lifecycle.  Every state
transition creates an append-only audit record in the same DB
transaction.

The state machine enforces the canonical transitions from
DISPUTE_ENGINE.md.  Invalid transitions are rejected with a
structured error.

An extensible hook system allows downstream steps (e.g. Step 2e
gap detection) to attach callbacks to specific transitions.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy.orm import Session
from transitions import Machine, MachineError

from app.models.audit import ActorType, DisputeStateTransition
from app.models.dispute import DisputeInstance, DisputeStatus

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Canonical transitions from DISPUTE_ENGINE.md
# ---------------------------------------------------------------------------
# Format: (trigger_name, source_state, dest_state)
DISPUTE_TRANSITIONS = [
    # Identified
    {"trigger": "begin_evidence", "source": DisputeStatus.IDENTIFIED.value, "dest": DisputeStatus.EVIDENCE_GATHERING.value},
    {"trigger": "dismiss", "source": DisputeStatus.IDENTIFIED.value, "dest": DisputeStatus.DISMISSED.value},
    # Evidence Gathering
    {"trigger": "draft_letter", "source": DisputeStatus.EVIDENCE_GATHERING.value, "dest": DisputeStatus.LETTER_DRAFTED.value},
    {"trigger": "abandon", "source": DisputeStatus.EVIDENCE_GATHERING.value, "dest": DisputeStatus.ABANDONED.value},
    # Letter Drafted
    {"trigger": "send_letter", "source": DisputeStatus.LETTER_DRAFTED.value, "dest": DisputeStatus.LETTER_SENT.value},
    {"trigger": "request_revision", "source": DisputeStatus.LETTER_DRAFTED.value, "dest": DisputeStatus.REVISION_REQUESTED.value},
    # Revision Requested — go back to drafting
    {"trigger": "draft_letter", "source": DisputeStatus.REVISION_REQUESTED.value, "dest": DisputeStatus.LETTER_DRAFTED.value},
    # Letter Sent
    {"trigger": "confirm_dispatch", "source": DisputeStatus.LETTER_SENT.value, "dest": DisputeStatus.AWAITING_RESPONSE.value},
    # Awaiting Response
    {"trigger": "receive_response", "source": DisputeStatus.AWAITING_RESPONSE.value, "dest": DisputeStatus.RESPONSE_RECEIVED.value},
    {"trigger": "escalate_timeout", "source": DisputeStatus.AWAITING_RESPONSE.value, "dest": DisputeStatus.ESCALATED.value},
    # Response Received
    {"trigger": "resolve_success", "source": DisputeStatus.RESPONSE_RECEIVED.value, "dest": DisputeStatus.RESOLVED_SUCCESS.value},
    {"trigger": "resolve_denied", "source": DisputeStatus.RESPONSE_RECEIVED.value, "dest": DisputeStatus.RESOLVED_DENIED.value},
    {"trigger": "mark_under_review", "source": DisputeStatus.RESPONSE_RECEIVED.value, "dest": DisputeStatus.UNDER_REVIEW.value},
    # Under Review
    {"trigger": "resolve_success", "source": DisputeStatus.UNDER_REVIEW.value, "dest": DisputeStatus.RESOLVED_SUCCESS.value},
    {"trigger": "resolve_denied", "source": DisputeStatus.UNDER_REVIEW.value, "dest": DisputeStatus.RESOLVED_DENIED.value},
    # Escalated
    {"trigger": "file_cfpb_complaint", "source": DisputeStatus.ESCALATED.value, "dest": DisputeStatus.CFPB_COMPLAINT_FILED.value},
    {"trigger": "refer_legal", "source": DisputeStatus.ESCALATED.value, "dest": DisputeStatus.LEGAL_REFERRAL.value},
    # Resolved Success → Cross-Bureau Check
    {"trigger": "check_cross_bureau", "source": DisputeStatus.RESOLVED_SUCCESS.value, "dest": DisputeStatus.CROSS_BUREAU_CHECK.value},
    # Cross-Bureau Check
    {"trigger": "fully_resolve", "source": DisputeStatus.CROSS_BUREAU_CHECK.value, "dest": DisputeStatus.FULLY_RESOLVED.value},
]

# States used by the machine — derive from enum
DISPUTE_STATES = [s.value for s in DisputeStatus]

# FCRA 30-day response window
FCRA_RESPONSE_WINDOW_DAYS = 30


class WorkflowError(Exception):
    """Raised when a workflow transition fails."""

    def __init__(self, message: str, error_code: str = "WORKFLOW_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


# ---------------------------------------------------------------------------
# Hook registry for extensible callbacks on transitions
# ---------------------------------------------------------------------------
# Key: (from_state, to_state) or just to_state
# Value: list of callables that receive (instance, db, metadata)
_transition_hooks: dict[tuple[str, str], list[Callable]] = {}


def register_transition_hook(
    from_state: str,
    to_state: str,
    callback: Callable[[DisputeInstance, Session, dict], None],
) -> None:
    """Register a callback for a specific state transition.

    Step 2e will use this to attach gap detection on the
    Resolved Success → Cross-Bureau Check transition.
    """
    key = (from_state, to_state)
    _transition_hooks.setdefault(key, []).append(callback)


def _fire_hooks(
    from_state: str,
    to_state: str,
    instance: DisputeInstance,
    db: Session,
    metadata: dict,
) -> None:
    """Fire registered hooks for a transition."""
    key = (from_state, to_state)
    for hook in _transition_hooks.get(key, []):
        try:
            hook(instance, db, metadata)
        except Exception:
            logger.exception(
                "Hook failed for %s → %s on instance %s",
                from_state,
                to_state,
                instance.id,
            )


# ---------------------------------------------------------------------------
# Workflow service
# ---------------------------------------------------------------------------


class DisputeWorkflowService:
    """Manages dispute state transitions with audit logging.

    Uses the transitions library to enforce the canonical state machine
    from DISPUTE_ENGINE.md.  Every transition is logged as an append-only
    DisputeStateTransition record in the same DB transaction.
    """

    def get_allowed_triggers(self, current_state: str) -> list[str]:
        """Return the trigger names available from a given state."""
        allowed = []
        for t in DISPUTE_TRANSITIONS:
            if t["source"] == current_state:
                allowed.append(t["trigger"])
        return allowed

    def apply_transition(
        self,
        instance: DisputeInstance,
        trigger: str,
        actor_type: ActorType,
        actor_id: str,
        db: Session,
        metadata: dict[str, Any] | None = None,
    ) -> DisputeStateTransition:
        """Apply a state transition to a dispute instance.

        - Validates the transition is allowed from the current state
        - Updates instance.current_state
        - Creates an append-only DisputeStateTransition record
        - Sets response_due_at on Letter Sent → Awaiting Response
        - Fires registered hooks for the transition
        - All writes happen in the same transaction

        Raises WorkflowError if the transition is invalid.
        """
        from_state = (
            instance.current_state.value
            if hasattr(instance.current_state, "value")
            else instance.current_state
        )

        # Build a temporary Machine to validate + execute the transition.
        # Default model='self' makes the Machine itself the model object.
        machine = Machine(
            states=DISPUTE_STATES,
            transitions=DISPUTE_TRANSITIONS,
            initial=from_state,
            auto_transitions=False,
            send_event=False,
        )

        # Validate that the trigger is allowed
        trigger_fn = getattr(machine, trigger, None)
        if trigger_fn is None or not callable(trigger_fn):
            raise WorkflowError(
                f"Unknown trigger '{trigger}'",
                error_code="UNKNOWN_TRIGGER",
            )

        try:
            trigger_fn()
        except MachineError as exc:
            raise WorkflowError(
                f"Transition '{trigger}' not allowed from state '{from_state}'",
                error_code="INVALID_TRANSITION",
            ) from exc

        to_state = machine.state

        # Update the instance state
        instance.current_state = DisputeStatus(to_state)

        # Set 30-day FCRA response window when dispatch is confirmed
        if (
            from_state == DisputeStatus.LETTER_SENT.value
            and to_state == DisputeStatus.AWAITING_RESPONSE.value
        ):
            instance.response_due_at = datetime.now(timezone.utc) + timedelta(
                days=FCRA_RESPONSE_WINDOW_DAYS
            )

        # Create append-only audit record
        transition_metadata = metadata or {}
        transition_record = DisputeStateTransition(
            id=uuid.uuid4(),
            instance_id=instance.id,
            from_state=from_state,
            to_state=to_state,
            trigger=trigger,
            actor_type=actor_type,
            actor_id=actor_id,
            metadata_=transition_metadata,
        )

        db.add(transition_record)
        # State change + transition log in the same transaction
        db.flush()

        # Fire registered hooks (e.g. gap detection on success → cross-bureau)
        _fire_hooks(from_state, to_state, instance, db, transition_metadata)

        db.commit()
        db.refresh(instance)
        db.refresh(transition_record)

        logger.info(
            "Transition: instance=%s %s → %s (trigger=%s, actor=%s/%s)",
            instance.id,
            from_state,
            to_state,
            trigger,
            actor_type.value if hasattr(actor_type, "value") else actor_type,
            actor_id,
        )

        return transition_record

    def get_instance(
        self, instance_id: uuid.UUID, db: Session
    ) -> DisputeInstance | None:
        """Retrieve a dispute instance by ID."""
        return (
            db.query(DisputeInstance)
            .filter(DisputeInstance.id == instance_id)
            .first()
        )

    def get_transition_history(
        self, instance_id: uuid.UUID, db: Session
    ) -> list[DisputeStateTransition]:
        """Return the full append-only transition history for an instance."""
        return (
            db.query(DisputeStateTransition)
            .filter(DisputeStateTransition.instance_id == instance_id)
            .order_by(DisputeStateTransition.created_at.asc())
            .all()
        )

    def check_and_escalate_overdue(
        self,
        db: Session,
        now: datetime | None = None,
    ) -> dict[str, int]:
        """Check for dispute instances past their 30-day FCRA response window.

        Idempotent: only escalates instances currently in AWAITING_RESPONSE.
        If an instance has already been escalated, it is skipped.

        Returns {"checked": N, "escalated": M}.
        """
        if now is None:
            now = datetime.now(timezone.utc)

        # Query instances that are overdue
        overdue_instances = (
            db.query(DisputeInstance)
            .filter(
                DisputeInstance.current_state == DisputeStatus.AWAITING_RESPONSE,
                DisputeInstance.response_due_at.isnot(None),
                DisputeInstance.response_due_at <= now,
            )
            .all()
        )

        checked = len(overdue_instances)
        escalated = 0

        for instance in overdue_instances:
            try:
                self.apply_transition(
                    instance=instance,
                    trigger="escalate_timeout",
                    actor_type=ActorType.SYSTEM,
                    actor_id="celery:check_dispute_deadlines",
                    db=db,
                    metadata={
                        "reason": "FCRA 30-day response window expired",
                        "response_due_at": instance.response_due_at.isoformat(),
                        "escalated_at": now.isoformat(),
                    },
                )
                escalated += 1
            except WorkflowError:
                # Idempotent: if already escalated or in wrong state, skip
                logger.warning(
                    "Skipped escalation for instance %s — already transitioned",
                    instance.id,
                )

        logger.info(
            "Deadline check: checked=%d, escalated=%d", checked, escalated
        )
        return {"checked": checked, "escalated": escalated}
