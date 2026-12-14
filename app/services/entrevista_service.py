"""Servicio de entrevista simulada adaptativa (RF-12..RF-17)."""

from __future__ import annotations

import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.caso import Caso, Consentimiento
from app.models.entrevista import Entrevista, EntrevistaTurno, PreguntaBanco
from app.models.enums import EstadoEntrevista, FasePregunta, ModalidadEntrevista
from app.models.informe import Auditoria
from app.models.usuario import Usuario
from app.schemas.entrevista import (
    AyudaAlertaItem,
    AyudaRequest,
    AyudaResponse,
    EntrevistaEstadoResponse,
    EntrevistaIniciarRequest,
    EntrevistaIniciarResponse,
    PreguntaItem,
    TranscripcionTurnoItem,
    TurnoCreateRequest,
    TurnoCreateResponse,
)
from app.services import ia_service, stt_service, tts_service
from app.services.auditoria_helper import registrar_auditoria
from app.services.filtro_prohibido import filtrar_preguntas

_ALERTAS_LOCK = threading.Lock()
_ALERTAS_AYUDA: dict[UUID, AyudaAlertaItem] = {}


def _build_pregunta_item(pregunta: PreguntaBanco, modalidad: str) -> PreguntaItem:
    """Construye PreguntaItem y sintetiza audio local con Piper si la modalidad es voz."""
    audio_url: str | None = None
    if modalidad == ModalidadEntrevista.VOZ.value:
        tts_res = tts_service.sintetizar_texto(pregunta.texto_original)
        if tts_res.generado and tts_res.audio_path:
            audio_url = f"/api/v1/entrevistas/audio/{Path(tts_res.audio_path).name}"
    return PreguntaItem(
        pregunta_id=pregunta.id,
        texto=pregunta.texto_original,
        fase=_enum_str(pregunta.fase),
        audio_url=audio_url,
    )

_ORDEN_FASES = [
    FasePregunta.APERTURA.value,
    FasePregunta.EXPERIENCIA.value,
    FasePregunta.SITUACIONES.value,
    FasePregunta.CIERRE.value,
]


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _preguntas_ordenadas_permitidas(db: Session) -> list[PreguntaBanco]:
    todas = db.scalars(
        select(PreguntaBanco).where(PreguntaBanco.activo.is_(True))
    ).all()
    permitidas = filtrar_preguntas(todas)
    orden_map = {fase: idx for idx, fase in enumerate(_ORDEN_FASES)}
    return sorted(
        permitidas,
        key=lambda p: (orden_map.get(_enum_str(p.fase), 99), str(p.id)),
    )


def iniciar_entrevista(
    db: Session,
    caso_id: UUID,
    payload: EntrevistaIniciarRequest,
    usuario: Usuario,
) -> EntrevistaIniciarResponse:
    """Inicia una entrevista tras verificar consentimiento vigente (RF-03, RF-12, RF-14)."""
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    consentimiento = db.scalars(
        select(Consentimiento).where(Consentimiento.caso_id == caso_id)
    ).first()
    if consentimiento is None or consentimiento.revocado_en is not None:
        raise InclulabError(
            "consentimiento_requerido",
            "El caso no cuenta con consentimiento vigente",
            403,
        )

    now = _utcnow()
    entrevista = Entrevista(
        caso_id=caso_id,
        estado=EstadoEntrevista.EN_CURSO,
        modalidad=ModalidadEntrevista(payload.modalidad),
        iniciada_en=now,
    )
    db.add(entrevista)
    db.flush()

    preguntas = _preguntas_ordenadas_permitidas(db)
    primera = (
        _build_pregunta_item(preguntas[0], payload.modalidad)
        if preguntas
        else None
    )

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="iniciar_entrevista",
        entidad="entrevista",
        entidad_id=entrevista.id,
        detalle={"caso_id": str(caso_id), "modalidad": payload.modalidad},
    )
    db.commit()

    return EntrevistaIniciarResponse(
        entrevista_id=entrevista.id,
        modalidad=payload.modalidad,
        primera_pregunta=primera,
        iniciada_en=now,
    )


def registrar_turno(
    db: Session,
    entrevista_id: UUID,
    payload: TurnoCreateRequest,
    usuario: Usuario,
) -> TurnoCreateResponse:
    """Registra un turno de entrevista, ejecuta STT/resumen con cita y selecciona siguiente pregunta."""
    entrevista = db.get(Entrevista, entrevista_id)
    if entrevista is None:
        raise InclulabError("entrevista_no_encontrada", "Entrevista no encontrada", 404)

    pregunta = db.get(PreguntaBanco, payload.pregunta_id)
    if pregunta is None:
        raise InclulabError("pregunta_no_encontrada", "Pregunta no encontrada", 404)

    transcript = payload.respuesta_texto
    if not transcript and payload.respuesta_audio_path:
        stt_res = stt_service.transcribir_audio(payload.respuesta_audio_path)
        transcript = stt_res.text

    resumen_data = ia_service.resumir_respuesta(
        pregunta=pregunta.texto_original,
        respuesta=transcript or "",
    )

    turno = EntrevistaTurno(
        entrevista_id=entrevista_id,
        pregunta_id=payload.pregunta_id,
        respuesta_texto=payload.respuesta_texto,
        respuesta_audio_path=payload.respuesta_audio_path,
        transcript=transcript,
        timestamp_inicio=payload.timestamp_inicio,
        timestamp_fin=payload.timestamp_fin or _utcnow(),
        cita=resumen_data.get("cita"),
        resumen=resumen_data.get("resumen"),
    )
    db.add(turno)
    db.flush()

    turnos_previos = db.scalars(
        select(EntrevistaTurno.pregunta_id).where(
            EntrevistaTurno.entrevista_id == entrevista_id
        )
    ).all()
    respondidas = set(turnos_previos) | {payload.pregunta_id}

    siguiente = None
    modalidad_str = _enum_str(entrevista.modalidad)
    for p in _preguntas_ordenadas_permitidas(db):
        if p.id not in respondidas:
            siguiente = _build_pregunta_item(p, modalidad_str)
            break

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="registrar_turno",
        entidad="entrevista_turno",
        entidad_id=turno.id,
        detalle={"entrevista_id": str(entrevista_id)},
    )
    db.commit()

    return TurnoCreateResponse(
        turno_id=turno.id,
        transcript=turno.transcript,
        resumen=turno.resumen,
        cita=turno.cita,
        siguiente_pregunta=siguiente,
    )


def cambiar_estado(
    db: Session,
    entrevista_id: UUID,
    estado: str,
    usuario: Usuario,
) -> EntrevistaEstadoResponse:
    """Actualiza el estado de la entrevista (en_pausa, en_curso, completada)."""
    entrevista = db.get(Entrevista, entrevista_id)
    if entrevista is None:
        raise InclulabError("entrevista_no_encontrada", "Entrevista no encontrada", 404)

    now = _utcnow()
    entrevista.estado = EstadoEntrevista(estado)
    if estado == EstadoEntrevista.COMPLETADA.value:
        entrevista.terminada_en = now
    db.add(entrevista)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion=f"entrevista_{estado}",
        entidad="entrevista",
        entidad_id=entrevista.id,
    )
    db.commit()

    return EntrevistaEstadoResponse(
        entrevista_id=entrevista.id,
        estado=estado,
        timestamp=now,
    )


def solicitar_ayuda(
    db: Session,
    entrevista_id: UUID,
    payload: AyudaRequest,
    usuario: Usuario,
) -> AyudaResponse:
    """Emite y registra alerta de ayuda al panel del especialista (<2s RF-17)."""
    entrevista = db.get(Entrevista, entrevista_id)
    if entrevista is None:
        raise InclulabError("entrevista_no_encontrada", "Entrevista no encontrada", 404)

    now = _utcnow()
    alerta_id = uuid4()
    alerta = AyudaAlertaItem(
        alerta_id=alerta_id,
        entrevista_id=entrevista.id,
        caso_id=entrevista.caso_id,
        mensaje=payload.mensaje,
        usuario_id=usuario.id,
        creado_en=now,
        atendida=False,
    )
    with _ALERTAS_LOCK:
        _ALERTAS_AYUDA[alerta_id] = alerta

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="solicitar_ayuda",
        entidad="entrevista",
        entidad_id=entrevista.id,
        detalle={"mensaje": payload.mensaje, "alerta_id": str(alerta_id)},
    )
    db.commit()
    return AyudaResponse(enviado=True, timestamp=now, alerta_id=alerta_id)


def _reconstruir_alertas_desde_bd(db: Session) -> dict[UUID, AyudaAlertaItem]:
    """Reconstruye el estado de alertas de ayuda desde Auditoria + Entrevista (RF-17)."""
    eventos = db.scalars(
        select(Auditoria)
        .where(
            Auditoria.entidad == "entrevista",
            Auditoria.accion.in_(["solicitar_ayuda", "atender_ayuda"]),
        )
        .order_by(Auditoria.timestamp.asc())
    ).all()

    entrevista_ids = {ev.entidad_id for ev in eventos}
    casos_por_entrevista: dict[UUID, UUID] = {}
    if entrevista_ids:
        entrevistas = db.scalars(
            select(Entrevista).where(Entrevista.id.in_(entrevista_ids))
        ).all()
        casos_por_entrevista = {e.id: e.caso_id for e in entrevistas}

    alertas: dict[UUID, AyudaAlertaItem] = {}
    for ev in eventos:
        detalle = ev.detalle or {}
        raw_id = detalle.get("alerta_id")
        if not raw_id:
            continue
        try:
            alerta_id = UUID(str(raw_id))
        except ValueError:
            continue

        if ev.accion == "solicitar_ayuda":
            caso_id = casos_por_entrevista.get(ev.entidad_id)
            if caso_id is None:
                continue
            alertas[alerta_id] = AyudaAlertaItem(
                alerta_id=alerta_id,
                entrevista_id=ev.entidad_id,
                caso_id=caso_id,
                mensaje=str(detalle.get("mensaje", "")),
                usuario_id=ev.usuario_id,
                creado_en=ev.timestamp,
                atendida=False,
            )
        elif ev.accion == "atender_ayuda" and alerta_id in alertas:
            alertas[alerta_id] = alertas[alerta_id].model_copy(
                update={"atendida": True, "atendida_en": ev.timestamp}
            )
    return alertas


def listar_ayudas_pendientes(db: Session | None = None) -> list[AyudaAlertaItem]:
    """Retorna alertas de ayuda pendientes ordenadas de más reciente a más antigua (RF-17)."""
    if db is not None:
        alertas_bd = _reconstruir_alertas_desde_bd(db)
        pendientes = [a for a in alertas_bd.values() if not a.atendida]
    else:
        with _ALERTAS_LOCK:
            pendientes = [a for a in _ALERTAS_AYUDA.values() if not a.atendida]
    return sorted(pendientes, key=lambda a: a.creado_en, reverse=True)


def atender_ayuda(
    db: Session, alerta_id: UUID, usuario: Usuario
) -> AyudaAlertaItem:
    """Marca una alerta de ayuda como atendida por el especialista (RF-17)."""
    now = _utcnow()
    with _ALERTAS_LOCK:
        alerta = _ALERTAS_AYUDA.get(alerta_id)

    if alerta is None:
        alertas_bd = _reconstruir_alertas_desde_bd(db)
        alerta = alertas_bd.get(alerta_id)

    if alerta is None:
        raise InclulabError(
            "alerta_no_encontrada", "Alerta de ayuda no encontrada", 404
        )

    actualizada = alerta.model_copy(update={"atendida": True, "atendida_en": now})
    with _ALERTAS_LOCK:
        _ALERTAS_AYUDA[alerta_id] = actualizada

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="atender_ayuda",
        entidad="entrevista",
        entidad_id=actualizada.entrevista_id,
        detalle={"alerta_id": str(alerta_id)},
    )
    db.commit()
    return actualizada


def obtener_transcripcion(
    db: Session,
    entrevista_id: UUID,
    usuario: Usuario,
) -> list[TranscripcionTurnoItem]:
    """Retorna la lista ordenada de turnos con transcripción y marcas de tiempo (RF-15)."""
    entrevista = db.get(Entrevista, entrevista_id)
    if entrevista is None:
        raise InclulabError("entrevista_no_encontrada", "Entrevista no encontrada", 404)

    turnos = db.scalars(
        select(EntrevistaTurno)
        .where(EntrevistaTurno.entrevista_id == entrevista_id)
        .order_by(EntrevistaTurno.timestamp_inicio.asc())
    ).all()
    return [
        TranscripcionTurnoItem(
            turno_id=t.id,
            pregunta_id=t.pregunta_id,
            transcript=t.transcript,
            timestamp_inicio=t.timestamp_inicio,
            timestamp_fin=t.timestamp_fin,
            cita=t.cita,
            resumen=t.resumen,
        )
        for t in turnos
    ]
