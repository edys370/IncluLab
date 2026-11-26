"""Helper compartido para registrar eventos en la bitácora de auditoría inmutable (RF-41)."""

from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from sqlmodel import Session

from app.models.informe import Auditoria


def registrar_auditoria(
    db: Session,
    *,
    usuario_id: UUID,
    accion: str,
    entidad: str,
    entidad_id: UUID,
    detalle: Optional[dict[str, Any]] = None,
) -> Auditoria:
    """Inserta un registro inmutable en la tabla auditoria."""
    entry = Auditoria(
        usuario_id=usuario_id,
        accion=accion,
        entidad=entidad,
        entidad_id=entidad_id,
        detalle=detalle,
    )
    db.add(entry)
    return entry
