from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger

from app.jobs.backup import backup_sqlite, upload_backup_to_drive_if_configured
from app.jobs.sheets_sync import run_sheets_sync_once

_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler
    sched = BackgroundScheduler(timezone="UTC")
    def _sync_sheets() -> None:
        n = run_sheets_sync_once()
        if n:
            logger.info("Sheets sync: {} linhas marcadas como sincronizadas", n)

    sched.add_job(_sync_sheets, "interval", seconds=60, id="sheets_sync", replace_existing=True)
    sched.add_job(
        lambda: backup_sqlite(),
        "cron",
        hour=3,
        minute=15,
        id="sqlite_backup",
        replace_existing=True,
    )
    sched.add_job(
        lambda: upload_backup_to_drive_if_configured(),
        "cron",
        day_of_week="sun",
        hour=4,
        minute=0,
        id="drive_backup",
        replace_existing=True,
    )
    sched.start()
    _scheduler = sched
    logger.info("APScheduler iniciado")
    return sched


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
