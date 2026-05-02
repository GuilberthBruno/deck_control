from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.auth.deps import require_gerente_or_admin, require_roles
from app.models.orm import FichaTecnica, Produto, UserRole, Usuario
from app.schemas.dto import FichaTecnicaIn, ProdutoCreate

router = APIRouter()


class ProdutoOut(BaseModel):
    id: int
    nome: str
    preco_venda: float
    ativo: bool

    model_config = {"from_attributes": True}


@router.get("", response_model=list[ProdutoOut])
def list_produtos(
    user: Annotated[Usuario, Depends(require_roles(UserRole.garcom, UserRole.gerente))],
) -> list[Produto]:
    return list(Produto.select().where(Produto.loja_id == user.loja_id).order_by(Produto.nome))


@router.post("", response_model=ProdutoOut, status_code=status.HTTP_201_CREATED)
def create_produto(
    body: ProdutoCreate,
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> Produto:
    return Produto.create(
        loja_id=user.loja_id,
        nome=body.nome,
        preco_venda=body.preco_venda,
        categoria_id=body.categoria_id,
    )


@router.post("/{produto_id}/ficha", status_code=status.HTTP_204_NO_CONTENT)
def set_ficha(
    produto_id: int,
    body: list[FichaTecnicaIn],
    user: Annotated[Usuario, Depends(require_gerente_or_admin)],
) -> None:
    p = Produto.get_or_none((Produto.id == produto_id) & (Produto.loja_id == user.loja_id))
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Produto não encontrado")
    FichaTecnica.delete().where(FichaTecnica.produto_id == produto_id).execute()
    for line in body:
        FichaTecnica.create(
            loja_id=user.loja_id,
            produto=p,
            insumo_id=line.insumo_id,
            qtd_consumida=line.qtd_consumida,
        )
