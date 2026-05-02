from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from peewee import fn

from app.auth.deps import require_gerente_or_admin
from app.models.orm import BaixaVenda, Insumo, Usuario, VendaDia
from app.services import stock_service

router = APIRouter()


class DashboardOut(BaseModel):
    faturamento_periodo: float
    cmv_periodo: float
    margem_bruta_pct: float
    insumos_abaixo_minimo: int


@router.get("/dashboard", response_model=DashboardOut)
def dashboard(
    inicio: date,
    fim: date,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> DashboardOut:
    rows = list(
        VendaDia.select().where(
            (VendaDia.loja_id == user.loja_id)
            & (VendaDia.data >= inicio)
            & (VendaDia.data <= fim)
        )
    )
    fat = sum(r.pix + r.ifood + r.cartao + r.especie for r in rows)
    cmv = stock_service.cmv_periodo(user.loja_id, inicio, fim)
    margem = ((fat - cmv) / fat * 100.0) if fat > 0 else 0.0
    abaixo = (
        Insumo.select()
        .where(
            (Insumo.loja_id == user.loja_id)
            & (Insumo.ativo == True)  # noqa: E712
            & (Insumo.qtd_atual < Insumo.qtd_minima)
        )
        .count()
    )
    return DashboardOut(
        faturamento_periodo=round(fat, 2),
        cmv_periodo=cmv,
        margem_bruta_pct=round(margem, 2),
        insumos_abaixo_minimo=int(abaixo),
    )


@router.get("/top-produtos")
def top_produtos(
    inicio: date,
    fim: date,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> list[dict]:
    q = (
        BaixaVenda.select(BaixaVenda.produto_id, fn.SUM(BaixaVenda.qtd).alias("total"))
        .where(
            (BaixaVenda.loja_id == user.loja_id)
            & (BaixaVenda.data >= inicio)
            & (BaixaVenda.data <= fim)
        )
        .group_by(BaixaVenda.produto_id)
        .order_by(fn.SUM(BaixaVenda.qtd).desc())
        .limit(20)
    )
    return [{"produto_id": row.produto_id, "qtd": float(row.total)} for row in q]
