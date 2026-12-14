"""Router de entrevista simulada adaptativa (RF-12..RF-18)."""

import os
import uuid
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse

from app.core.deps import get_db, require_role
from app.core.errors import InclulabError
from app.schemas.entrevista import (
    AudioUploadResponse,
    AyudaAlertaItem,
    AyudaRequest,
    AyudaResponse,
    EntrevistaEstadoResponse,
    EntrevistaIniciarRequest,
    EntrevistaIniciarResponse,
    TranscripcionTurnoItem,
    TurnoCreateRequest,
    TurnoCreateResponse,
)
from app.services import entrevista_service

router = APIRouter(prefix="/entrevistas", tags=["entrevistas"])

_ALLOWED_AUDIO_EXTS = {".wav", ".webm", ".ogg", ".mp3", ".m4a"}


@router.post(
    "/audio",
    response_model=AudioUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Subir audio grabado en navegador para transcripción STT",
)
async def subir_audio_entrevista(
    file: UploadFile = File(...),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
):
    """Guarda localmente un audio de respuesta para pasarlo luego a /turnos (RNF-06)."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_AUDIO_EXTS:
        raise InclulabError(
            "audio_extension_invalida",
            f"Extensión de audio no permitida: '{ext or 'vacía'}'",
            400,
        )

    content = await file.read()
    if not content:
        raise InclulabError("audio_vacio", "El archivo de audio está vacío", 400)

    upload_dir = Path(os.getenv("STT_UPLOAD_DIR", "/tmp/inclulab_stt")).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"stt_{uuid.uuid4().hex}{ext}"
    target = upload_dir / safe_name
    target.write_bytes(content)

    return AudioUploadResponse(
        audio_path=str(target),
        filename=safe_name,
        size_bytes=len(content),
    )


@router.get(
    "/audio/{filename}",
    status_code=status.HTTP_200_OK,
    summary="Descargar audio TTS generado localmente para la entrevista",
)
def obtener_audio_tts(
    filename: str,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
):
    """Sirve un archivo WAV generado localmente por Piper dentro de PIPER_OUTPUT_DIR."""
    if Path(filename).name != filename or not filename.endswith(".wav"):
        raise InclulabError("audio_invalido", "Nombre de archivo de audio inválido", 400)

    output_dir = Path(os.getenv("PIPER_OUTPUT_DIR", "/tmp/inclulab_tts")).resolve()
    target = (output_dir / filename).resolve()
    if target.parent != output_dir or not target.is_file():
        raise InclulabError("audio_no_encontrado", "Audio TTS no encontrado", 404)

    return FileResponse(path=str(target), media_type="audio/wav", filename=filename)


@router.get(
    "/ayudas-pendientes",
    response_model=list[AyudaAlertaItem],
    status_code=status.HTTP_200_OK,
    summary="Listar alertas de ayuda pendientes",
)
def listar_ayudas_pendientes(
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna alertas de ayuda activas para el panel del especialista (RF-17)."""
    return entrevista_service.listar_ayudas_pendientes(db=db)


@router.post(
    "/ayudas/{alerta_id}/atender",
    response_model=AyudaAlertaItem,
    status_code=status.HTTP_200_OK,
    summary="Marcar alerta de ayuda como atendida",
)
def atender_ayuda(
    alerta_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Marca una alerta de ayuda como atendida por el especialista (RF-17)."""
    return entrevista_service.atender_ayuda(
        db=db, alerta_id=alerta_id, usuario=current_user
    )


@router.post(
    "/{caso_id}/iniciar",
    response_model=EntrevistaIniciarResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Iniciar entrevista simulada",
)
def iniciar_entrevista(
    caso_id: UUID,
    payload: EntrevistaIniciarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Inicia la entrevista tras verificar consentimiento vigente y devuelve la primera pregunta."""
    return entrevista_service.iniciar_entrevista(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{entrevista_id}/turnos",
    response_model=TurnoCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar turno de entrevista",
)
def registrar_turno(
    entrevista_id: UUID,
    payload: TurnoCreateRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Procesa respuesta (texto o audio), ejecuta STT/resumen con cita y selecciona siguiente pregunta."""
    return entrevista_service.registrar_turno(
        db=db, entrevista_id=entrevista_id, payload=payload, usuario=current_user
    )


@router.post(
    "/{entrevista_id}/pausar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Pausar entrevista",
)
def pausar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Pausa una entrevista en curso."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="en_pausa", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/retomar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Retomar entrevista",
)
def retomar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retoma una entrevista pausada."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="en_curso", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/terminar",
    response_model=EntrevistaEstadoResponse,
    status_code=status.HTTP_200_OK,
    summary="Terminar entrevista",
)
def terminar_entrevista(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Finaliza la entrevista marcándola como completada."""
    return entrevista_service.cambiar_estado(
        db=db, entrevista_id=entrevista_id, estado="completada", usuario=current_user
    )


@router.post(
    "/{entrevista_id}/ayuda",
    response_model=AyudaResponse,
    status_code=status.HTTP_200_OK,
    summary="Enviar alerta de ayuda al especialista",
)
def solicitar_ayuda(
    entrevista_id: UUID,
    payload: AyudaRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Emite evento de ayuda al panel del especialista (<2s RF-17)."""
    return entrevista_service.solicitar_ayuda(
        db=db, entrevista_id=entrevista_id, payload=payload, usuario=current_user
    )


@router.get(
    "/{entrevista_id}/transcripcion",
    response_model=list[TranscripcionTurnoItem],
    status_code=status.HTTP_200_OK,
    summary="Obtener transcripción con marcas de tiempo",
)
def obtener_transcripcion(
    entrevista_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Retorna la lista de turnos con transcripción y marcas de tiempo."""
    return entrevista_service.obtener_transcripcion(
        db=db, entrevista_id=entrevista_id, usuario=current_user
    )
