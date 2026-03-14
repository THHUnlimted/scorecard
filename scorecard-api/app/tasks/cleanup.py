"""Celery tasks for cleaning up stale/stuck records.

Runs periodically via Celery Beat to transition CreditReportImport records
stuck in 'processing' status beyond a timeout threshold to 'failed'.
"""

import logging
from datetime import datetime, timedelta, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

# Imports stuck in 'processing' longer than this are marked failed
STALE_IMPORT_THRESHOLD_MINUTES = 30


@celery_app.task(
    name="app.tasks.cleanup.cleanup_stale_imports",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def cleanup_stale_imports(self) -> dict:
    """Find CreditReportImport records stuck in 'processing' and mark them failed.

    A report import that has been in 'processing' for longer than
    STALE_IMPORT_THRESHOLD_MINUTES is presumed to have crashed or timed out.
    This task transitions those records to 'failed' with an explanatory message.
    """
    from app.database import get_session_local
    from app.models.report_import import CreditReportImport, ImportStatus

    db = None
    try:
        db = get_session_local()()
        cutoff = datetime.now(tz=timezone.utc) - timedelta(
            minutes=STALE_IMPORT_THRESHOLD_MINUTES
        )

        stale_imports = (
            db.query(CreditReportImport)
            .filter(
                CreditReportImport.status == ImportStatus.PROCESSING.value,
                CreditReportImport.created_at < cutoff,
            )
            .all()
        )

        cleaned = 0
        for record in stale_imports:
            record.status = ImportStatus.FAILED.value
            record.error_message = (
                "Import timed out after "
                f"{STALE_IMPORT_THRESHOLD_MINUTES} minutes. "
                "Please try uploading your report again."
            )
            cleaned += 1
            logger.info(
                "Marked stale import %s as failed (created_at=%s)",
                record.id,
                record.created_at,
            )

        if cleaned:
            db.commit()
            logger.info("Cleaned up %d stale import(s)", cleaned)
        else:
            logger.debug("No stale imports found")

        return {"status": "completed", "cleaned": cleaned}

    except Exception as exc:
        logger.exception("cleanup_stale_imports failed")
        if db:
            db.rollback()
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            return {"status": "failed", "reason": "max_retries_exceeded"}
    finally:
        if db:
            db.close()
