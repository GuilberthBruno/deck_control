"""
Importa histórico de faturamento das abas `mes_ano` da planilha Google para a tabela `vendas_dia`.

Uso:
  python scripts/import_legacy.py --credentials secrets/planilha-deck.json --spreadsheet "Faturamento_Deck"
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.db import db  # noqa: E402
from app.models.orm import VendaDia, create_tables  # noqa: E402
from app.sheets.service import (  # noqa: E402
    MESES_REVERSO,
    create_client,
    open_spreadsheet_by_name_or_id,
    parse_day_from_cell,
)


def _parse_tab_title(title: str) -> tuple[int, int] | None:
    m = re.match(r"^(.+)_(\d{4})$", title.strip())
    if not m:
        return None
    mes_nome, ano_s = m.group(1).lower(), int(m.group(2))
    if mes_nome not in MESES_REVERSO:
        return None
    mes = int(MESES_REVERSO[mes_nome])
    return ano_s, mes


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--credentials", required=True)
    p.add_argument("--spreadsheet", default="Faturamento_Deck")
    p.add_argument("--spreadsheet-id", default="")
    args = p.parse_args()

    if db.is_closed():
        db.connect(reuse_if_open=True)
    create_tables()

    ctx = create_client(args.credentials)
    ss = open_spreadsheet_by_name_or_id(
        ctx.client, args.spreadsheet, args.spreadsheet_id or None
    )

    imported = 0
    for ws in ss.worksheets():
        parsed = _parse_tab_title(ws.title)
        if not parsed:
            continue
        year, month = parsed
        rows = ws.get_all_values()
        if len(rows) < 2:
            continue
        for row in rows[1:]:
            if not row or len(row) < 5:
                continue
            day = parse_day_from_cell(row[0])
            if day is None:
                continue
            try:
                pix = float(str(row[1]).replace(",", ".").replace("R$", "").strip() or 0)
                ifood = float(str(row[2]).replace(",", ".").replace("R$", "").strip() or 0)
                cartao = float(str(row[3]).replace(",", ".").replace("R$", "").strip() or 0)
                especie = float(str(row[4]).replace(",", ".").replace("R$", "").strip() or 0)
            except ValueError:
                continue
            d = date(year, month, day)
            existing = VendaDia.get_or_none((VendaDia.loja_id == 1) & (VendaDia.data == d))
            if existing:
                existing.pix = pix
                existing.ifood = ifood
                existing.cartao = cartao
                existing.especie = especie
                existing.sheets_synced_at = None
                existing.save()
            else:
                VendaDia.create(
                    loja_id=1,
                    data=d,
                    pix=pix,
                    ifood=ifood,
                    cartao=cartao,
                    especie=especie,
                )
            imported += 1

    print(f"Importação concluída. Linhas gravadas/atualizadas: {imported}")


if __name__ == "__main__":
    main()
