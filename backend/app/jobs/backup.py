from __future__ import annotations

import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path

from loguru import logger

from app.config import get_settings


def backup_sqlite() -> Path | None:
    s = get_settings()
    src = s.sqlite_path
    if not src.is_file():
        logger.warning("Backup: banco não encontrado {}", src)
        return None

    backup_root = Path("backups")
    backup_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    dest = backup_root / f"deck_{stamp}.db"
    shutil.copy2(src, dest)
    logger.info("Backup criado {}", dest)

    cutoff = datetime.utcnow() - timedelta(days=s.backup_retention_days)
    for p in backup_root.glob("deck_*.db"):
        try:
            mtime = datetime.utcfromtimestamp(p.stat().st_mtime)
            if mtime < cutoff:
                p.unlink(missing_ok=True)
                logger.info("Backup antigo removido {}", p)
        except OSError:
            pass

    weekly = backup_root / "weekly"
    weekly.mkdir(exist_ok=True)
    if datetime.utcnow().weekday() == 6:
        wdest = weekly / f"deck_week_{stamp}.db"
        shutil.copy2(src, wdest)

    return dest


def upload_backup_to_drive_if_configured() -> None:
    s = get_settings()
    folder_id = (s.drive_backup_folder_id or "").strip()
    if not folder_id:
        return
    cred_path = Path(s.credentials_path)
    if not cred_path.is_file():
        return
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload

        from app.sheets.service import SCOPES

        creds = Credentials.from_service_account_file(str(cred_path), scopes=SCOPES)
        service = build("drive", "v3", credentials=creds, cache_discovery=False)
        latest = backup_sqlite()
        if not latest or not latest.is_file():
            return
        body = {"name": latest.name, "parents": [folder_id]}
        media = MediaFileUpload(str(latest), mimetype="application/x-sqlite3", resumable=False)
        service.files().create(body=body, media_body=media, fields="id").execute()
        logger.info("Upload Drive concluído {}", latest.name)
    except Exception:
        logger.exception("Falha no upload para o Drive")
