"""Router de informes accesibles y generación de PDF WeasyPrint (RF-36..RF-39)."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse

from app.core.deps import get_db, require_role
from app.schemas.informe import (
    InformeAprobarRequest,
    InformeAprobarResponse,
    InformeGenerarPdfResponse,
    InformeResponse,
)
from app.services import informe_service

router = APIRouter(prefix="/informes", tags=["informes"])


@router.get(
    "/{caso_id}",
    response_model=InformeResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener informe del caso",
)
def obtener_informe(
    caso_id: UUID,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Obtiene el informe actual (borrador, aprobado o entregado) de un caso."""
    return informe_service.obtener_informe(
        db=db, caso_id=caso_id, usuario=current_user
    )


@router.post(
    "/{caso_id}/generar-pdf",
    response_model=InformeGenerarPdfResponse,
    status_code=status.HTTP_200_OK,
    summary="Generar PDF accesible del informe",
)
def generar_pdf(
    caso_id: UUID,
    formato: str = Query(default="estandar"),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Genera el PDF accesible (estándar o lectura_facil) mediante WeasyPrint."""
    return informe_service.generar_pdf(
        db=db, caso_id=caso_id, usuario=current_user, formato=formato
    )


@router.get(
    "/{caso_id}/pdf",
    status_code=status.HTTP_200_OK,
    summary="Descargar PDF accesible del informe",
)
def descargar_pdf(
    caso_id: UUID,
    formato: str = Query(default="estandar"),
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Sirve el archivo PDF generado del informe para descarga/vista previa en navegador."""
    pdf_path = informe_service.obtener_pdf_path(
        db=db, caso_id=caso_id, formato=formato
    )
    suffix = "_lectura_facil" if formato == "lectura_facil" else ""
    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=f"informe_{caso_id}{suffix}.pdf",
    )


@router.post(
    "/{caso_id}/aprobar",
    response_model=InformeAprobarResponse,
    status_code=status.HTTP_200_OK,
    summary="Aprobar informe final",
)
def aprobar_informe(
    caso_id: UUID,
    payload: InformeAprobarRequest,
    current_user=Depends(require_role("especialista", "coordinador", "admin")),
    db=Depends(get_db),
):
    """Aprueba el informe final del caso."""
    return informe_service.aprobar_informe(
        db=db, caso_id=caso_id, payload=payload, usuario=current_user
    )
