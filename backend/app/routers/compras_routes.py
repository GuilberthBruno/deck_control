from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel

from app.auth.deps import require_gerente_or_admin
from app.models.orm import Compra, Usuario
from app.schemas.dto import CompraCreate
from app.services import stock_service

router = APIRouter()


class CompraOut(BaseModel):
    id: int
    fornecedor_id: int | None

    model_config = {"from_attributes": True}


@router.post("", response_model=CompraOut, status_code=status.HTTP_201_CREATED)
def criar_compra(
    body: CompraCreate,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> Compra:
    itens = [(i.insumo_id, i.qtd, i.preco_unitario) for i in body.itens]
    return stock_service.registrar_compra(
        usuario=user,
        loja_id=user.loja_id,
        fornecedor_id=body.fornecedor_id,
        data=body.data,
        observacoes=body.observacoes,
        itens=itens,
    )


@router.get("", response_model=list[CompraOut])
def list_compras(user: Annotated[Usuario, Depends(require_gerente_or_admin)]) -> list[Compra]:
    return list(
        Compra.select()
        .where(Compra.loja_id == user.loja_id)
        .order_by(Compra.id.desc())
        .limit(200)
    )
