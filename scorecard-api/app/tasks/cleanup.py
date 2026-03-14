"""Cleanup Celery tasks — stale import record recovery.

Runs every 15 minutes via Celery Beat. Marks PROCESSING records
older than 30 minutes as FAILED so they don't block re-uploads.
"""

import logging
from datetime import datetime, timedelta, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

STALE_THRESHOLD_MINUTES = 30


@celery_app.task(
    name="app.tasks.cleanup.cleanup_stale_imports",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def cleanup_stale_imports(self) -> dict:
    """Mark PROCESSING imports older than 30 minutes as FAILED.

    Returns {"checked": N, "cleaned": M}.
    """
    from app.database import get_session_local
    from app.models.report_import import CreditReportImport, ImportStatus

    db = None
    try:
        db = get_session_local()()
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=STALE_THRESHOLD_MINUTES)

        stale = (
            db.query(CreditReportImport)
            .filter(
                CreditReportImport.status == ImportStatus.PROCESSING.value,
                CreditReportImport.created_at <= cutoff,
            )
            .all()
        )

        for record in stale:
            record.status = ImportStatus.FAILED.value
            record.error_message = "Import timed out"

        db.commit()

        logger.info(
            "cleanup_stale_imports: cleaned=%d stale PROCESSING records",
            len(stale),
        )
        return {"checked": len(stale), "cleaned": len(stale)}
    except Exception as exc:
        logger.exception("cleanup_stale_imports failed: %s", exc)
        if db:
            db.rollback()
        try:
            self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            logger.error("cleanup_stale_imports: max retries exceeded")
            return {"checked": 0, "cleaned": 0, "error": str(exc)}
    finally:
        if db is not None:
            db.close()
