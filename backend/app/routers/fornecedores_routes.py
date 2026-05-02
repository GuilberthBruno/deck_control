from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.auth.deps import require_gerente_or_admin
from app.models.orm import Fornecedor, Usuario
from app.schemas.dto import FornecedorCreate

router = APIRouter()


class FornecedorOut(BaseModel):
    id: int
    nome: str
    cnpj: str | None
    contato: str | None

    model_config = {"from_attributes": True}


@router.get("", response_model=list[FornecedorOut])
def list_fornecedores(user: Annotated[Usuario, Depends(require_gerente_or_admin)]) -> list[Fornecedor]:
    return list(
        Fornecedor.select().where(Fornecedor.loja_id == user.loja_id).order_by(Fornecedor.nome)
    )


@router.post("", response_model=FornecedorOut, status_code=status.HTTP_201_CREATED)
def create_fornecedor(
    body: FornecedorCreate,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> Fornecedor:
    return Fornecedor.create(
        loja_id=user.loja_id,
        nome=body.nome,
        cnpj=body.cnpj,
        contato=body.contato,
        observacoes=body.observacoes,
    )


@router.delete("/{fid}", status_code=status.HTTP_204_NO_CONTENT)
def delete_fornecedor(
    fid: int,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> None:
    f = Fornecedor.get_or_none((Fornecedor.id == fid) & (Fornecedor.loja_id == user.loja_id))
    if not f:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Fornecedor não encontrado")
    f.delete_instance()
