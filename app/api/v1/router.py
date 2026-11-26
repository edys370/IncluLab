"""Router principal de la API v1 de INCLULAB-AI."""

from fastapi import APIRouter

from app.api.v1.routers import (
    admin,
    auth,
    casos,
    compatibilidad,
    entrevistas,
    estaciones,
    estadisticas,
    fichas,
    informes,
    perfiles,
    puestos,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(casos.router)
api_router.include_router(fichas.router)
api_router.include_router(entrevistas.router)
api_router.include_router(estaciones.router)
api_router.include_router(perfiles.router)
api_router.include_router(puestos.router)
api_router.include_router(compatibilidad.router)
api_router.include_router(informes.router)
api_router.include_router(admin.router)
api_router.include_router(estadisticas.router)
