"""Worker de recálculo batch de compatibilidad laboral para un perfil."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.enums import EstadoPuesto
from app.models.puesto import Puesto
from app.models.usuario import Usuario
from app.repositories.perfiles_repo import PerfilesRepo
from app.schemas.puesto import (
    CompatibilidadCalcularRequest,
    CompatibilidadCalcularResponse,
)
from app.services import compatibilidad_service


def recalcular_para_perfil(
    db: Session,
    perfil_id: UUID,
    usuario: Usuario,
    con_ajustes: bool = False,
) -> list[CompatibilidadCalcularResponse]:
    """Recalcula la compatibilidad de un perfil aprobado contra todos los puestos activos."""
    perfil = PerfilesRepo(db).get_by_id(perfil_id)
    if perfil is None:
        raise InclulabError("perfil_no_encontrado", "Perfil no encontrado", 404)

    puestos_activos = list(
        db.scalars(select(Puesto).where(Puesto.estado == EstadoPuesto.ACTIVO)).all()
    )

    resultados: list[CompatibilidadCalcularResponse] = []
    for puesto in puestos_activos:
        req = CompatibilidadCalcularRequest(
            perfil_id=perfil.id,
            puesto_id=puesto.id,
            con_ajustes=con_ajustes,
        )
        resultados.append(
            compatibilidad_service.calcular(db=db, payload=req, usuario=usuario)
        )

    return resultados
