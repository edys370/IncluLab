"""Servicio de perfil funcional-laboral integrado y aprobación (RF-26..RF-28)."""

from __future__ import annotations

from datetime import UTC, datetime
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
    return datetime.now(UTC)


def _calcular_puntaje_entrevista(turnos: list[EntrevistaTurno]) -> int:
    """Calcula puntaje 0-100 a partir de turnos respondidos y resumidos en entrevista."""
    scores: list[int] = []
    for turno in turnos:
        tiene_respuesta = bool((turno.transcript or turno.respuesta_texto or "").strip())
        tiene_resumen = bool((turno.resumen or "").strip())
        if tiene_respuesta and tiene_resumen:
            scores.append(100)
        elif tiene_respuesta:
            scores.append(75)
        else:
            scores.append(0)
    return max(0, min(100, round(sum(scores) / len(scores))))


def _calcular_puntaje_estacion(ejecuciones: list[EstacionEjecucion]) -> int:
    """Calcula puntaje 0-100 a partir de mediciones reales y estado de cada ejecución."""
    scores: list[int] = []
    for ej in ejecuciones:
        med = ej.mediciones or {}
        if "aciertos" in med:
            aciertos = max(0.0, float(med.get("aciertos") or 0))
            errores = max(0.0, float(med.get("errores") or 0))
            if "errores" in med or "total" in med:
                total = max(1.0, float(med.get("total") or (aciertos + errores)))
                scores.append(min(100, round((aciertos / total) * 100)))
            else:
                scores.append(min(100, round(min(aciertos, 10.0) * 10)))
        elif "fps_promedio" in med or "frames_procesados" in med:
            fps = float(med.get("fps_promedio") or 0)
            frames = int(med.get("frames_procesados") or 0)
            if fps >= 15:
                scores.append(min(100, round(60 + fps)))
            elif fps > 0:
                scores.append(70)
            elif frames > 0:
                scores.append(75)
            else:
                scores.append(50)
        else:
            estado_str = ej.estado.value if hasattr(ej.estado, "value") else str(ej.estado)
            scores.append(80 if estado_str == "completada" else (50 if estado_str == "detenida" else 60))
    return max(0, min(100, round(sum(scores) / len(scores))))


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
                "valor": _calcular_puntaje_entrevista(turnos),
                "fuente": "entrevista",
                "turnos_count": len(turnos),
            }

    ejecuciones = db.scalars(
        select(EstacionEjecucion).where(EstacionEjecucion.caso_id == caso_id)
    ).all()
    if ejecuciones:
        dimensiones["desempeno_estacion"] = {
            "valor": _calcular_puntaje_estacion(ejecuciones),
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
