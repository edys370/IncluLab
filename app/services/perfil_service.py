"""Servicio de perfil funcional-laboral integrado y aprobación (RF-26..RF-28)."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.entrevista import Entrevista, EntrevistaTurno
from app.models.enums import EstadoCaso
from app.models.estacion import EstacionEjecucion
from app.models.ficha import FichaFuncional
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario
from app.schemas.perfil import (
    PerfilAprobarRequest,
    PerfilAprobarResponse,
    PerfilResponse,
)
from app.services import ia_service
from app.services.auditoria_helper import registrar_auditoria


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _integrar_dimensiones(db: Session, caso_id: UUID) -> dict:
    """Integra ficha CIF + entrevistas + estaciones con trazabilidad a fuente (RF-26)."""
    dimensiones: dict[str, dict] = {}

    ficha = db.scalars(
        select(FichaFuncional)
        .where(FichaFuncional.caso_id == caso_id)
        .order_by(FichaFuncional.version.desc())
    ).first()
    if ficha is not None:
        cif_codes = ficha.datos.get("cif_codes") or ficha.datos.get("codigos_cif") or {}
        if isinstance(cif_codes, dict):
            for code, calificador in cif_codes.items():
                # Calificador CIF 0=sin dificultad -> 100%, 4=dificultad completa -> 20%
                nivel = max(0, min(100, int(100 - int(calificador) * 20)))
                dimensiones[code] = {
                    "valor": nivel,
                    "fuente": "ficha_cif",
                    "ficha_version": ficha.version,
                }

    entrevistas = db.scalars(select(Entrevista).where(Entrevista.caso_id == caso_id)).all()
    if entrevistas:
        turnos = []
        for ent in entrevistas:
            turnos.extend(
                db.scalars(
                    select(EntrevistaTurno).where(EntrevistaTurno.entrevista_id == ent.id)
                ).all()
            )
        if turnos:
            dimensiones["comunicacion_entrevista"] = {
                "valor": 80,
                "fuente": "entrevista",
                "turnos_count": len(turnos),
            }

    ejecuciones = db.scalars(
        select(EstacionEjecucion).where(EstacionEjecucion.caso_id == caso_id)
    ).all()
    if ejecuciones:
        dimensiones["desempeno_estacion"] = {
            "valor": 85,
            "fuente": "estacion_jetson",
            "ejecuciones_count": len(ejecuciones),
        }

    return dimensiones


def obtener_perfil(db: Session, caso_id: UUID, usuario: Usuario) -> PerfilResponse:
    """Obtiene el perfil vigente o lo integra automáticamente desde las fuentes del caso."""
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    perfil = db.scalars(
        select(PerfilFuncional)
        .where(PerfilFuncional.caso_id == caso_id)
        .order_by(PerfilFuncional.version.desc())
    ).first()

    if perfil is None:
        dimensiones = _integrar_dimensiones(db, caso_id)
        borrador = ia_service.generar_borrador_perfil(
            codigo_seudonimo=caso.codigo_seudonimo,
            dimensiones=dimensiones,
        )
        perfil = PerfilFuncional(
            caso_id=caso_id,
            version=1,
            dimensiones=dimensiones,
            texto_borrador=borrador,
            aprobado=False,
        )
        db.add(perfil)
        db.commit()
        db.refresh(perfil)

    return PerfilResponse(
        perfil_id=perfil.id,
        caso_id=perfil.caso_id,
        version=perfil.version,
        dimensiones=perfil.dimensiones,
        texto_borrador=perfil.texto_borrador,
        aprobado=perfil.aprobado,
    )


def aprobar_perfil(
    db: Session,
    caso_id: UUID,
    payload: PerfilAprobarRequest,
    usuario: Usuario,
) -> PerfilAprobarResponse:
    """Aprueba el perfil funcional tras validar que tiene dimensiones evaluadas (RF-28)."""
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    estado_caso = caso.estado.value if hasattr(caso.estado, "value") else str(caso.estado)
    if estado_caso == EstadoCaso.REVOCADO.value:
        raise InclulabError(
            "perfil_no_aprobable",
            "No se puede aprobar el perfil de un caso revocado",
            403,
        )

    perfil = db.scalars(
        select(PerfilFuncional)
        .where(PerfilFuncional.caso_id == caso_id)
        .order_by(PerfilFuncional.version.desc())
    ).first()
    if perfil is None or not perfil.dimensiones:
        raise InclulabError(
            "perfil_no_aprobable",
            "El perfil no tiene dimensiones suficientes para aprobar",
            403,
        )

    now = _utcnow()
    if payload.texto_editado is not None:
        perfil.texto_borrador = payload.texto_editado
    perfil.aprobado = True
    perfil.aprobado_por = payload.aprobado_por or usuario.id
    perfil.aprobado_en = now
    db.add(perfil)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="aprobar_perfil",
        entidad="perfil_funcional",
        entidad_id=perfil.id,
        detalle={"caso_id": str(caso_id)},
    )
    db.commit()

    return PerfilAprobarResponse(
        perfil_id=perfil.id,
        aprobado=True,
        aprobado_en=now,
    )
