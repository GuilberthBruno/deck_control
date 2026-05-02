from typing import Annotated

from fastapi import APIRouter, Depends

from app.auth.deps import require_gerente_or_admin
from app.jobs.sheets_sync import run_sheets_sync_once
from app.models.orm import Usuario

router = APIRouter()


@router.post("/sheets")
def sync_sheets_now(user: Annotated[Usuario, Depends(require_gerente_or_admin)]) -> dict:
    n = run_sheets_sync_once()
    return {"updated_rows": n, "usuario": user.email}
