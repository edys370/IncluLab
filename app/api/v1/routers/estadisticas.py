"""Router de estadísticas agregadas anonimizadas con grupos >= 5 (RF-39)."""

from fastapi import APIRouter, Depends, Query, status

from app.core.deps import get_db, require_role
from app.schemas.auditoria import EstadisticasResponse
from app.services import admin_service

router = APIRouter(prefix="/admin/estadisticas", tags=["estadisticas"])


@router.get(
    "",
    response_model=EstadisticasResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener estadísticas agregadas anonimizadas",
)
def obtener_estadisticas(
    tipo: str = Query(default="evaluaciones"),
    periodo: str = Query(default="mensual"),
    current_user=Depends(require_role("coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna estadísticas agregadas anonimizadas garantizando grupos mínimos de 5."""
    return admin_service.obtener_estadisticas(db=db, tipo=tipo, periodo=periodo)
