from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.auth.deps import require_roles
from app.models.orm import BaixaVenda, UserRole, Usuario
from app.schemas.dto import BaixaVendaIn
from app.services import stock_service

router = APIRouter()


class BaixaOut(BaseModel):
    id: int
    produto_id: int
    qtd: float

    model_config = {"from_attributes": True}


@router.post("", response_model=list[BaixaOut], status_code=status.HTTP_201_CREATED)
def baixa(
    body: BaixaVendaIn,
    user: Annotated[Usuario, Depends(require_roles(UserRole.garcom, UserRole.gerente))],
) -> list[BaixaVenda]:
    linhas = [(l.produto_id, l.qtd) for l in body.linhas]
    return stock_service.registrar_baixa_venda(
        usuario=user, loja_id=user.loja_id, data=body.data, linhas=linhas
    )
