"""Pre-fill service for creating follow-up disputes from gap recommendations.

When gap detection finds a tradeline missing at another bureau, this
service creates a new Dispute + DisputeInstance pre-populated with data
from the successful resolution.  Evidence metadata is cloned (not raw
files) and letter structure is adapted for the target bureau.
"""

import logging
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models.audit import DisputeEvidence
from app.models.dispute import Bureau, Dispute, DisputeInstance, DisputeStatus
from app.models.gap import GapRecommendation, GapStatus

logger = logging.getLogger(__name__)


@dataclass
class PreFillResult:
    """Result of a pre-fill operation."""

    dispute_id: uuid.UUID
    instance_id: uuid.UUID
    bureau: str
    creditor_name: str
    cloned_evidence_count: int


class PreFillService:
    """Creates pre-filled follow-up disputes from gap recommendations."""

    def create_prefilled_dispute(
        self,
        gap: GapRecommendation,
        db: Session,
    ) -> PreFillResult:
        """Create a new dispute and instance from a gap recommendation.

        Clones the source dispute's evidence metadata and creates a new
        instance targeting the bureau where the gap was detected.

        The gap recommendation status is updated to PREFILLED.

        Does NOT modify the resolved source dispute/instance.
        """
        source_instance = gap.source_instance
        source_dispute = source_instance.dispute

        # Create new parent dispute
        new_dispute = Dispute(
            id=uuid.uuid4(),
            user_id=gap.user_id,
            tradeline_id=source_dispute.tradeline_id,
            bureau=gap.target_bureau,
            error_type=source_dispute.error_type,
            description=(
                f"Follow-up: {source_dispute.description or source_dispute.error_type} "
                f"(pre-filled from {gap.source_bureau} resolution)"
            ),
        )
        db.add(new_dispute)

        # Create new instance at the target bureau
        new_instance = DisputeInstance(
            id=uuid.uuid4(),
            dispute_id=new_dispute.id,
            user_id=gap.user_id,
            bureau=Bureau(gap.target_bureau),
            current_state=DisputeStatus.IDENTIFIED,
            creditor_name=gap.creditor_name,
            account_number_last4=source_instance.account_number_last4,
            reported_balance=source_instance.reported_balance,
        )
        db.add(new_instance)

        # Clone evidence metadata from source dispute
        source_evidence = (
            db.query(DisputeEvidence)
            .filter(DisputeEvidence.dispute_id == source_dispute.id)
            .all()
        )

        cloned_count = 0
        for evidence in source_evidence:
            cloned = DisputeEvidence(
                id=uuid.uuid4(),
                dispute_id=new_dispute.id,
                user_id=gap.user_id,
                evidence_type=evidence.evidence_type,
                description=(
                    f"{evidence.description or ''} "
                    f"(cloned from {gap.source_bureau} dispute)"
                ).strip(),
                file_reference=evidence.file_reference,
            )
            db.add(cloned)
            cloned_count += 1

        # Update gap recommendation status
        gap.status = GapStatus.PREFILLED
        gap.prefilled_instance_id = new_instance.id

        db.flush()

        logger.info(
            "Pre-filled dispute: gap=%s → dispute=%s instance=%s "
            "bureau=%s evidence_cloned=%d",
            gap.id,
            new_dispute.id,
            new_instance.id,
            gap.target_bureau,
            cloned_count,
        )

        return PreFillResult(
            dispute_id=new_dispute.id,
            instance_id=new_instance.id,
            bureau=gap.target_bureau,
            creditor_name=gap.creditor_name,
            cloned_evidence_count=cloned_count,
        )
