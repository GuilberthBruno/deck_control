from fastapi import APIRouter, Depends

from app.db import get_db
from app.routers import (
    auth_routes,
    baixas_routes,
    compras_routes,
    fornecedores_routes,
    insumos_routes,
    produtos_routes,
    relatorios_routes,
    sync_routes,
    usuarios_routes,
    vendas_routes,
)

api_router = APIRouter(prefix="/api", dependencies=[Depends(get_db)])
api_router.include_router(auth_routes.router, prefix="/auth", tags=["auth"])
api_router.include_router(usuarios_routes.router, prefix="/usuarios", tags=["usuarios"])
api_router.include_router(vendas_routes.router, prefix="/vendas", tags=["vendas"])
api_router.include_router(insumos_routes.router, prefix="/insumos", tags=["insumos"])
api_router.include_router(produtos_routes.router, prefix="/produtos", tags=["produtos"])
api_router.include_router(fornecedores_routes.router, prefix="/fornecedores", tags=["fornecedores"])
api_router.include_router(compras_routes.router, prefix="/compras", tags=["compras"])
api_router.include_router(baixas_routes.router, prefix="/baixas", tags=["baixas"])
api_router.include_router(relatorios_routes.router, prefix="/relatorios", tags=["relatorios"])
api_router.include_router(sync_routes.router, prefix="/sync", tags=["sync"])
