"""Tests unitarios para el modelo Informe (RF-37, RF-38)."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.caso import Caso
from app.models.enums import EstadoInforme
from app.models.informe import Informe
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario


def test_informe_ciclo_borrador_aprobado_entregado(
    session: Session,
    caso_registrado: Caso,
    perfil_aprobado: PerfilFuncional,
    usuario_coordinador: Usuario,
) -> None:
    """Valida el ciclo de vida del informe: borrador -> aprobado -> entregado (RF-37, RF-38)."""
    informe = Informe(
        caso_id=caso_registrado.id,
        perfil_id=perfil_aprobado.id,
        contenido_html="<h1>Informe Funcional</h1><p>Resumen accesible.</p>",
    )
    session.add(informe)
    session.flush()
    session.refresh(informe)

    assert informe.id is not None
    assert informe.estado == EstadoInforme.BORRADOR
    assert informe.aprobado_por is None
    assert informe.aprobado_en is None
    assert informe.pdf_path is None

    # Aprobar informe
    informe.estado = EstadoInforme.APROBADO
    informe.aprobado_por = usuario_coordinador.id
    informe.aprobado_en = datetime.now(UTC)
    informe.pdf_path = f"/media/informes/{informe.id}.pdf"
    session.add(informe)
    session.flush()
    session.refresh(informe)

    assert informe.estado == EstadoInforme.APROBADO
    assert informe.aprobado_por == usuario_coordinador.id
    assert informe.aprobado_en is not None
    assert informe.pdf_path.endswith(".pdf")

    # Marcar como entregado
    informe.estado = EstadoInforme.ENTREGADO
    session.add(informe)
    session.flush()
    session.refresh(informe)

    assert informe.estado == EstadoInforme.ENTREGADO
