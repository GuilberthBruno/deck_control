from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.deps import get_current_user, require_roles
from app.models.orm import UserRole, Usuario, VendaDia
from app.schemas.dto import LancamentoIn, VendaDiaOut
from app.services import vendas_service

router = APIRouter()


@router.post("/lancamento", response_model=VendaDiaOut)
def lancamento(
    body: LancamentoIn,
    user: Annotated[Usuario, Depends(require_roles(UserRole.garcom, UserRole.gerente))],
) -> VendaDia:
    return vendas_service.lancamento_valor(
        usuario=user,
        loja_id=user.loja_id,
        data=body.data,
        forma_slug=body.forma,
        modo=body.modo,
        valor=body.valor,
    )


@router.get("/dia/{d}", response_model=VendaDiaOut)
def get_dia(d: date, user: Annotated[Usuario, Depends(get_current_user)]) -> VendaDia:
    row = (
        VendaDia.select()
        .where((VendaDia.loja_id == user.loja_id) & (VendaDia.data == d))
        .first()
    )
    if not row:
        return vendas_service.get_or_create_venda_dia(user.loja_id, d)
    return row


@router.get("/periodo", response_model=list[VendaDiaOut])
def periodo(
    inicio: date,
    fim: date,
    user: Annotated[Usuario, Depends(get_current_user)],
) -> list[VendaDia]:
    return list(
        VendaDia.select()
        .where(
            (VendaDia.loja_id == user.loja_id)
            & (VendaDia.data >= inicio)
            & (VendaDia.data <= fim)
        )
        .order_by(VendaDia.data)
    )
