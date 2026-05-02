import json
from typing import Any

from app.models.orm import Auditoria, Usuario


def log(
    *,
    usuario: Usuario | None,
    acao: str,
    entidade: str,
    entidade_id: int | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    Auditoria.create(
        usuario=usuario,
        acao=acao,
        entidade=entidade,
        entidade_id=entidade_id,
        payload_json=json.dumps(payload, default=str) if payload else None,
    )
