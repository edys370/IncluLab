"""Servicio de informes accesibles y generación de PDF (RF-36..RF-39)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.caso import Caso
from app.models.enums import EstadoInforme
from app.models.informe import Informe
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario
from app.schemas.informe import (
    InformeAprobarRequest,
    InformeAprobarResponse,
    InformeGenerarPdfResponse,
    InformeResponse,
)
from app.services.auditoria_helper import registrar_auditoria

_PDF_DIR = Path("/tmp/inclulab_pdfs")


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _enum_str(val) -> str:
    return val.value if hasattr(val, "value") else str(val)


def _render_html_accesible(caso: Caso, perfil: PerfilFuncional) -> str:
    """Genera HTML semántico accesible (compatible con lectores de pantalla NVDA)."""
    return (
        "<html lang='es'><body>"
        f"<h1>Informe Funcional-Laboral {caso.codigo_seudonimo}</h1>"
        f"<section aria-label='Resumen'><h2>Perfil Funcional</h2>"
        f"<p>{perfil.texto_borrador or 'Perfil integrado sin observaciones.'}</p>"
        "</section></body></html>"
    )


def _obtener_o_crear_informe(db: Session, caso_id: UUID) -> Informe:
    caso = db.get(Caso, caso_id)
    if caso is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    informe = db.scalars(select(Informe).where(Informe.caso_id == caso_id)).first()
    if informe is not None:
        return informe

    perfil = db.scalars(
        select(PerfilFuncional)
        .where(PerfilFuncional.caso_id == caso_id)
        .order_by(PerfilFuncional.version.desc())
    ).first()
    if perfil is None:
        raise InclulabError(
            "perfil_no_encontrado",
            "El caso aún no tiene un perfil funcional para generar informe",
            404,
        )

    informe = Informe(
        caso_id=caso_id,
        perfil_id=perfil.id,
        estado=EstadoInforme.BORRADOR,
        contenido_html=_render_html_accesible(caso, perfil),
    )
    db.add(informe)
    db.commit()
    db.refresh(informe)
    return informe


def obtener_informe(db: Session, caso_id: UUID, usuario: Usuario) -> InformeResponse:
    """Retorna el informe del caso (creando borrador si existe perfil)."""
    informe = _obtener_o_crear_informe(db, caso_id)
    return InformeResponse(
        informe_id=informe.id,
        caso_id=informe.caso_id,
        perfil_id=informe.perfil_id,
        estado=_enum_str(informe.estado),
        contenido_html=informe.contenido_html,
        pdf_path=informe.pdf_path,
    )


def generar_pdf(
    db: Session, caso_id: UUID, usuario: Usuario
) -> InformeGenerarPdfResponse:
    """Genera archivo PDF accesible del informe mediante WeasyPrint o fallback local."""
    informe = _obtener_o_crear_informe(db, caso_id)
    _PDF_DIR.mkdir(parents=True, exist_ok=True)
    target_path = _PDF_DIR / f"informe_{caso_id}.pdf"
    html = informe.contenido_html or "<html><body><h1>Informe</h1></body></html>"

    try:
        from weasyprint import HTML  # type: ignore

        HTML(string=html).write_pdf(str(target_path))
    except Exception:
        # Fallback PDF mínimo válido cuando WeasyPrint no está disponible en el entorno
        target_path.write_bytes(
            b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"
        )

    now = _utcnow()
    informe.pdf_path = str(target_path)
    db.add(informe)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="generar_pdf",
        entidad="informe",
        entidad_id=informe.id,
        detalle={"pdf_path": str(target_path)},
    )
    db.commit()

    return InformeGenerarPdfResponse(pdf_path=str(target_path), generado_en=now)


def aprobar_informe(
    db: Session,
    caso_id: UUID,
    payload: InformeAprobarRequest,
    usuario: Usuario,
) -> InformeAprobarResponse:
    """Aprueba el informe final del caso."""
    informe = _obtener_o_crear_informe(db, caso_id)
    now = _utcnow()
    informe.estado = EstadoInforme.APROBADO
    informe.aprobado_por = payload.aprobado_por or usuario.id
    informe.aprobado_en = now
    db.add(informe)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="aprobar_informe",
        entidad="informe",
        entidad_id=informe.id,
    )
    db.commit()

    return InformeAprobarResponse(estado=EstadoInforme.APROBADO.value)


def obtener_pdf_path(db: Session, caso_id: UUID) -> Path:
    """Retorna la ruta del PDF generado para un caso o lanza 404 si no existe."""
    if db.get(Caso, caso_id) is None:
        raise InclulabError("caso_no_encontrado", "Caso no encontrado", 404)

    informe = db.scalars(select(Informe).where(Informe.caso_id == caso_id)).first()
    if informe is None or not informe.pdf_path:
        raise InclulabError("informe_pdf_no_encontrado", "El informe aún no tiene PDF generado", 404)

    target = Path(informe.pdf_path)
    if not target.is_file():
        raise InclulabError("informe_pdf_no_encontrado", "Archivo PDF no encontrado", 404)

    return target
