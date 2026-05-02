from datetime import date, datetime
from typing import Literal

from app.models.orm import FormaPagamento, UserRole, Usuario, VendaDia
from app.services import audit

Modo = Literal["increment", "set_final"]


def _forma_attr(slug: str) -> str:
    s = slug.strip().lower()
    if s not in ("pix", "ifood", "cartao", "especie"):
        raise ValueError("Forma de pagamento inválida")
    return s


def _effective_increment(typed: float, taxa_percentual: float) -> float:
    return round(typed * (1.0 - taxa_percentual / 100.0), 2)


def lancamento_valor(
    *,
    usuario: Usuario,
    loja_id: int,
    data: date,
    forma_slug: str,
    modo: Modo,
    valor: float,
) -> VendaDia:
    attr = _forma_attr(forma_slug)
    forma = (
        FormaPagamento.select()
        .where((FormaPagamento.loja_id == loja_id) & (FormaPagamento.slug == attr))
        .first()
    )
    if not forma:
        raise ValueError("Forma de pagamento não configurada")

    row = (
        VendaDia.select()
        .where((VendaDia.loja_id == loja_id) & (VendaDia.data == data))
        .first()
    )
    if row is None:
        row = VendaDia.create(loja_id=loja_id, data=data)

    before = float(getattr(row, attr))
    if modo == "increment":
        delta = _effective_increment(valor, float(forma.taxa_percentual))
        after = round(before + delta, 2)
    else:
        after = round(valor, 2)
        delta = round(after - before, 2)

    setattr(row, attr, after)
    row.sheets_synced_at = None
    row.updated_at = datetime.utcnow()
    row.save()

    audit.log(
        usuario=usuario,
        acao="venda_lancamento",
        entidade="vendas_dia",
        entidade_id=row.id,
        payload={"data": str(data), "forma": attr, "modo": modo, "antes": before, "depois": after},
    )
    return row


def get_or_create_venda_dia(loja_id: int, d: date) -> VendaDia:
    row = (
        VendaDia.select()
        .where((VendaDia.loja_id == loja_id) & (VendaDia.data == d))
        .first()
    )
    if row:
        return row
    return VendaDia.create(loja_id=loja_id, data=d)
