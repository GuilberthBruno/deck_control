from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.auth.deps import get_current_user
from app.auth.security import create_access_token, create_refresh_token, decode_token, verify_password
from app.models.orm import Usuario
from app.schemas.dto import LoginIn, RefreshIn, TokenPair, UserOut

router = APIRouter()


@router.post("/login", response_model=TokenPair)
def login(body: LoginIn) -> TokenPair:
    user = Usuario.get_or_none(Usuario.email == body.email)
    if not user or not user.ativo or not verify_password(body.password, user.senha_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais inválidas")
    extra = {"role": user.role}
    return TokenPair(
        access_token=create_access_token(user.email, extra=extra),
        refresh_token=create_refresh_token(user.email),
    )


@router.post("/refresh", response_model=TokenPair)
def refresh(body: RefreshIn) -> TokenPair:
    try:
        payload = decode_token(body.refresh_token)
    except Exception as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh inválido") from e
    if payload.get("typ") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    email = payload.get("sub")
    user = Usuario.get_or_none((Usuario.email == email) & (Usuario.ativo == True))  # noqa: E712
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuário não encontrado")
    extra = {"role": user.role}
    return TokenPair(
        access_token=create_access_token(user.email, extra=extra),
        refresh_token=create_refresh_token(user.email),
    )


@router.get("/me", response_model=UserOut)
def me(user: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
    return user
