from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path

from loguru import logger

from app.config import get_settings
from app.models.orm import VendaDia
from app.sheets.service import (
    batch_write_floats,
    create_client,
    get_cell_a1_for_day_and_kind,
    get_or_create_worksheet,
    month_name_from_number,
    open_spreadsheet_by_name_or_id,
    read_cell_float,
    write_cell_float,
)


def run_sheets_sync_once() -> int:
    s = get_settings()
    cred = Path(s.credentials_path)
    if not cred.is_file():
        logger.warning("Sheets sync: credenciais não encontradas em {}", cred)
        return 0

    ctx = create_client(cred)
    try:
        ss = open_spreadsheet_by_name_or_id(
            ctx.client, s.spreadsheet_name, s.spreadsheet_id or None
        )
    except Exception as e:
        logger.exception("Sheets sync: falha ao abrir planilha: {}", e)
        return 0

    updated = 0
    try:
        rows = list(
            VendaDia.select().where(
                (VendaDia.loja_id == 1)
                & (
                    VendaDia.sheets_synced_at.is_null()
                    | (VendaDia.updated_at > VendaDia.sheets_synced_at)
                )
            )
        )
        if not rows:
            return 0

        by_month: dict[tuple[int, int], list[VendaDia]] = defaultdict(list)
        for r in rows:
            by_month[(r.data.year, r.data.month)].append(r)

        for (year, month), lst in by_month.items():
            ws = get_or_create_worksheet(ss, month_name_from_number(month), year, month)
            cells: list[tuple[str, float]] = []
            for r in lst:
                day = r.data.day
                pairs = [
                    ("pix", float(r.pix)),
                    ("ifood", float(r.ifood)),
                    ("cartao", float(r.cartao)),
                    ("especie", float(r.especie)),
                ]
                for kind, val in pairs:
                    try:
                        a1, _ = get_cell_a1_for_day_and_kind(ws, day, kind)
                        cur = read_cell_float(ws, a1)
                        if abs(cur - val) > 0.005:
                            cells.append((a1, val))
                    except Exception as ex:
                        logger.warning("Sheets sync: dia {} forma {}: {}", day, kind, ex)
            try:
                if cells:
                    batch_write_floats(ws, cells)
            except Exception:
                logger.exception("Batch falhou, tentando célula a célula")
                for a1, val in cells:
                    try:
                        write_cell_float(ws, a1, val)
                    except Exception:
                        logger.exception("Falha em {}", a1)

            now = datetime.utcnow()
            for r in lst:
                r.sheets_synced_at = now
                r.save(only=[VendaDia.sheets_synced_at])
                updated += 1
        return updated
    except Exception:
        logger.exception("Sheets sync erro")
        return updated
