"""Motor determinista de compatibilidad laboral 0-100 con exclusión de variables protegidas (RF-32..RF-35)."""

from __future__ import annotations

from uuid import UUID

from sqlmodel import Session, select

from app.core.errors import InclulabError
from app.models.enums import VARIABLES_PROTEGIDAS
from app.models.perfil import PerfilFuncional
from app.models.puesto import AjusteRazonable, Compatibilidad, Puesto
from app.models.usuario import Usuario
from app.schemas.puesto import (
    CompatibilidadCalcularRequest,
    CompatibilidadCalcularResponse,
    CompatibilidadDescartarResponse,
    CompatibilidadRankingItem,
)
from app.services.auditoria_helper import registrar_auditoria


def _extraer_nivel_dimension(valor_raw) -> float:
    """Normaliza un valor de dimensión (0-5 o 0-100 o dict) a escala 0-100."""
    if isinstance(valor_raw, dict):
        val = valor_raw.get("valor", 50)
    else:
        val = valor_raw
    num = float(val)
    if num <= 5.0:
        return max(0.0, min(100.0, num * 20.0))
    return max(0.0, min(100.0, num))


def _sanitizar_dimensiones(data: dict) -> dict:
    """Excluye variables protegidas (edad, sexo, tipo_discapacidad, etnia) por RF-35."""
    return {k: v for k, v in (data or {}).items() if k not in VARIABLES_PROTEGIDAS}


def calcular(
    db: Session,
    payload: CompatibilidadCalcularRequest,
    usuario: Usuario,
) -> CompatibilidadCalcularResponse:
    """Calcula compatibilidad determinista 0-100 entre perfil aprobado y puesto."""
    perfil = db.get(PerfilFuncional, payload.perfil_id)
    if perfil is None:
        raise InclulabError("perfil_no_encontrado", "Perfil no encontrado", 404)
    if not perfil.aprobado:
        raise InclulabError(
            "perfil_no_aprobado",
            "Solo un perfil aprobado puede pasar a cálculo de compatibilidad",
            403,
        )

    puesto = db.get(Puesto, payload.puesto_id)
    if puesto is None:
        raise InclulabError("puesto_no_encontrado", "Puesto no encontrado", 404)

    dims_perfil = _sanitizar_dimensiones(perfil.dimensiones)
    demandas_puesto = _sanitizar_dimensiones(puesto.demandas)

    desglose: dict[str, int] = {}
    brechas: list[dict] = []
    ajustes_sugeridos: list[dict] = []

    claves = sorted(demandas_puesto.keys())
    if not claves:
        puntaje_final = 100
    else:
        puntajes_dim: list[float] = []
        for dim in claves:
            demanda_req = _extraer_nivel_dimension(demandas_puesto[dim])
            capacidad = (
                _extraer_nivel_dimension(dims_perfil[dim])
                if dim in dims_perfil
                else 50.0
            )
            if demanda_req <= 0:
                score_dim = 100.0
            else:
                score_dim = min(100.0, (capacidad / demanda_req) * 100.0)

            if capacidad < demanda_req:
                brecha_pts = round(demanda_req - capacidad, 2)
                brechas.append(
                    {
                        "dimension": dim,
                        "demanda": round(demanda_req, 2),
                        "capacidad": round(capacidad, 2),
                        "brecha": brecha_pts,
                    }
                )
                if payload.con_ajustes:
                    ajustes_db = db.scalars(
                        select(AjusteRazonable).where(
                            AjusteRazonable.dimension == dim,
                            AjusteRazonable.activo.is_(True),
                        )
                    ).all()
                    if ajustes_db:
                        score_dim = min(100.0, score_dim + 20.0)
                        for aj in ajustes_db:
                            ajustes_sugeridos.append(
                                {
                                    "dimension": aj.dimension,
                                    "descripcion": aj.descripcion,
                                    "costo_estimado": aj.costo_estimado,
                                    "referencia": aj.referencia,
                                }
                            )

            score_int = int(round(score_dim))
            desglose[dim] = score_int
            puntajes_dim.append(score_dim)

        puntaje_final = max(0, min(100, int(round(sum(puntajes_dim) / len(puntajes_dim)))))

    comp = Compatibilidad(
        perfil_id=perfil.id,
        puesto_id=puesto.id,
        puntaje=puntaje_final,
        con_ajustes=payload.con_ajustes,
        desglose=desglose,
        brechas=brechas,
        ajustes_sugeridos=ajustes_sugeridos,
    )
    db.add(comp)
    db.flush()

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="calcular_compatibilidad",
        entidad="compatibilidad",
        entidad_id=comp.id,
        detalle={"puntaje": puntaje_final, "con_ajustes": payload.con_ajustes},
    )
    db.commit()
    db.refresh(comp)

    return CompatibilidadCalcularResponse(
        compatibilidad_id=comp.id,
        puntaje=comp.puntaje,
        desglose=comp.desglose,
        brechas=brechas,
        ajustes_sugeridos=ajustes_sugeridos,
        variables_excluidas=sorted(VARIABLES_PROTEGIDAS),
    )


def obtener_ranking(
    db: Session,
    caso_id: UUID,
    usuario: Usuario,
) -> list[CompatibilidadRankingItem]:
    """Retorna el ranking de puestos compatibles para un caso ordenado por puntaje."""
    perfil = db.scalars(
        select(PerfilFuncional)
        .where(PerfilFuncional.caso_id == caso_id)
        .order_by(PerfilFuncional.version.desc())
    ).first()
    if perfil is None:
        return []

    rows = db.scalars(
        select(Compatibilidad)
        .where(Compatibilidad.perfil_id == perfil.id)
        .order_by(Compatibilidad.puntaje.desc())
    ).all()

    ranking: list[CompatibilidadRankingItem] = []
    for r in rows:
        puesto = db.get(Puesto, r.puesto_id)
        ranking.append(
            CompatibilidadRankingItem(
                compatibilidad_id=r.id,
                puesto_id=r.puesto_id,
                puesto_nombre=puesto.nombre if puesto else "Puesto",
                puntaje=r.puntaje,
                con_ajustes=r.con_ajustes,
                desglose=r.desglose,
                brechas=r.brechas if isinstance(r.brechas, list) else [],
                ajustes_sugeridos=(
                    r.ajustes_sugeridos
                    if isinstance(r.ajustes_sugeridos, list)
                    else []
                ),
                motivo_descarte=r.motivo_descarte,
            )
        )
    return ranking


def descartar(
    db: Session,
    compatibilidad_id: UUID,
    motivo: str,
    usuario: Usuario,
) -> CompatibilidadDescartarResponse:
    """Registra el motivo de descarte de una recomendación (RF-34)."""
    comp = db.get(Compatibilidad, compatibilidad_id)
    if comp is None:
        raise InclulabError(
            "compatibilidad_no_encontrada",
            "Registro de compatibilidad no encontrado",
            404,
        )

    comp.motivo_descarte = motivo
    db.add(comp)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        accion="descartar_compatibilidad",
        entidad="compatibilidad",
        entidad_id=comp.id,
        detalle={"motivo": motivo},
    )
    db.commit()

    return CompatibilidadDescartarResponse(guardado=True, motivo=motivo)
