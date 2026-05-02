from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import require_gerente_or_admin
from app.models.orm import Insumo, Usuario
from app.schemas.dto import InsumoCreate, InsumoOut

router = APIRouter()


@router.get("", response_model=list[InsumoOut])
def list_insumos(user: Annotated[Usuario, Depends(require_gerente_or_admin)]) -> list[Insumo]:
    return list(Insumo.select().where(Insumo.loja_id == user.loja_id).order_by(Insumo.nome))


@router.post("", response_model=InsumoOut, status_code=status.HTTP_201_CREATED)
def create_insumo(
    body: InsumoCreate,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> Insumo:
    return Insumo.create(
        loja_id=user.loja_id,
        nome=body.nome,
        categoria_id=body.categoria_id,
        unidade_id=body.unidade_id,
        qtd_minima=body.qtd_minima,
    )


@router.patch("/{insumo_id}/toggle", response_model=InsumoOut)
def toggle_ativo(
    insumo_id: int,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> Insumo:
    ins = Insumo.get_or_none((Insumo.id == insumo_id) & (Insumo.loja_id == user.loja_id))
    if not ins:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Insumo não encontrado")
    ins.ativo = not ins.ativo
    ins.save()
    return ins
