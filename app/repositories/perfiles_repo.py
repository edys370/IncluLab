"""Repositorio de acceso a datos de perfiles funcionales-laborales."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, select

from app.models.perfil import PerfilFuncional


class PerfilesRepo:
    """Encapsula consultas sobre PerfilFuncional."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, perfil_id: UUID) -> PerfilFuncional | None:
        """Obtiene un perfil funcional por su UUID o None si no existe."""
        return self.db.get(PerfilFuncional, perfil_id)

    def get_latest_by_caso(self, caso_id: UUID) -> PerfilFuncional | None:
        """Obtiene la versión más reciente del perfil funcional de un caso."""
        return self.db.scalars(
            select(PerfilFuncional)
            .where(PerfilFuncional.caso_id == caso_id)
            .order_by(PerfilFuncional.version.desc())
        ).first()

    def list_by_caso(self, caso_id: UUID) -> list[PerfilFuncional]:
        """Lista todas las versiones de perfil funcional de un caso (descendente)."""
        return list(
            self.db.scalars(
                select(PerfilFuncional)
                .where(PerfilFuncional.caso_id == caso_id)
                .order_by(PerfilFuncional.version.desc())
            ).all()
        )
