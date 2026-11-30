"""Repositorio de acceso a datos de casos, consentimientos e historial."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, func, select

from app.models.caso import Caso, CasoHistorial, Consentimiento


class CasosRepo:
    """Encapsula consultas sobre Caso, Consentimiento y CasoHistorial."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, caso_id: UUID) -> Caso | None:
        """Obtiene un caso por su UUID o None si no existe."""
        return self.db.get(Caso, caso_id)

    def get_by_codigo(self, codigo_seudonimo: str) -> Caso | None:
        """Obtiene un caso por su código seudónimo o None si no existe."""
        return self.db.scalars(
            select(Caso).where(Caso.codigo_seudonimo == codigo_seudonimo)
        ).first()

    def list_casos(
        self,
        estado: str | None = None,
        especialista_id: UUID | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[list[Caso], int]:
        """Lista casos paginados con filtros opcionales y retorna (items, total)."""
        stmt = select(Caso)
        count_stmt = select(func.count()).select_from(Caso)

        if estado is not None:
            stmt = stmt.where(Caso.estado == estado)
            count_stmt = count_stmt.where(Caso.estado == estado)
        if especialista_id is not None:
            stmt = stmt.where(Caso.especialista_id == especialista_id)
            count_stmt = count_stmt.where(Caso.especialista_id == especialista_id)

        total = int(self.db.scalar(count_stmt) or 0)
        items = list(
            self.db.scalars(
                stmt.order_by(Caso.updated_at.desc())
                .offset(max(0, page - 1) * size)
                .limit(size)
            ).all()
        )
        return items, total

    def get_consentimiento(self, caso_id: UUID) -> Consentimiento | None:
        """Obtiene el consentimiento asociado a un caso o None si no existe."""
        return self.db.scalars(
            select(Consentimiento).where(Consentimiento.caso_id == caso_id)
        ).first()

    def list_historial(self, caso_id: UUID) -> list[CasoHistorial]:
        """Lista las transiciones de estado de un caso en orden cronológico."""
        return list(
            self.db.scalars(
                select(CasoHistorial)
                .where(CasoHistorial.caso_id == caso_id)
                .order_by(CasoHistorial.timestamp.asc())
            ).all()
        )
