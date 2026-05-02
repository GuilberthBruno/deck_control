from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.auth.security import decode_token
from app.models.orm import UserRole, Usuario

security = HTTPBearer(auto_error=False)


def user_role(u: Usuario) -> UserRole:
    return UserRole(u.role)


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
) -> Usuario:
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token ausente")
    try:
        payload = decode_token(creds.credentials)
    except Exception as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido") from e
    if payload.get("typ") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Tipo de token inválido")
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token inválido")
    user = Usuario.get_or_none((Usuario.email == sub) & (Usuario.ativo == True))  # noqa: E712
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuário não encontrado")
    return user


def require_roles(*roles: UserRole):
    allowed = {r.value for r in roles}

    def _dep(user: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
        if user_role(user) == UserRole.admin:
            return user
        if user.role not in allowed:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissão negada")
        return user

    return _dep


def require_admin(user: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
    if user_role(user) != UserRole.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Apenas administrador")
    return user


def require_gerente_or_admin(user: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
    r = user_role(user)
    if r not in (UserRole.admin, UserRole.gerente):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Permissão negada")
    return user
