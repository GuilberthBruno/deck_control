from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import require_admin
from app.auth.security import hash_password
from app.models.orm import Usuario
from app.schemas.dto import UserCreate, UserOut

router = APIRouter()


@router.get("", response_model=list[UserOut])
def list_users(_: Annotated[Usuario, Depends(require_admin)]) -> list[Usuario]:
    return list(Usuario.select().order_by(Usuario.id))


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, _: Annotated[Usuario, Depends(require_admin)]) -> Usuario:
    if Usuario.get_or_none(Usuario.email == body.email):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "E-mail já cadastrado")
    u = Usuario.create(
        loja_id=1,
        email=body.email,
        nome=body.nome,
        senha_hash=hash_password(body.password),
        role=body.role.value,
        ativo=True,
    )
    return u
