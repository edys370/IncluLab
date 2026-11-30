"""Tests unitarios de repositorios, backup_service y workers (TDD)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.core.errors import InclulabError
from app.models.caso import Caso, CasoHistorial, Consentimiento
from app.models.enums import AceptadoPor, EstadoCaso, EstadoPuesto
from app.models.perfil import PerfilFuncional
from app.models.puesto import Puesto
from app.repositories.casos_repo import CasosRepo
from app.repositories.perfiles_repo import PerfilesRepo
from app.schemas.puesto import (
    CompatibilidadCalcularRequest,
    CompatibilidadCalcularResponse,
)
from app.services import backup_service
from app.workers import backup_worker, compatibilidad_worker


def test_casos_repo_crud_y_consultas(session, seeded_db) -> None:
    caso = seeded_db["caso"]
    especialista = seeded_db["especialista"]
    repo = CasosRepo(session)

    # get_by_id
    encontrado = repo.get_by_id(caso.id)
    assert encontrado is not None
    assert encontrado.id == caso.id
    assert repo.get_by_id(uuid4()) is None

    # get_by_codigo
    por_codigo = repo.get_by_codigo(caso.codigo_seudonimo)
    assert por_codigo is not None
    assert por_codigo.id == caso.id
    assert repo.get_by_codigo("CASO-INEXISTENTE") is None

    # list_casos con filtros y paginación
    otro_caso = Caso(
        codigo_seudonimo=f"CASO-{uuid4().hex[:6].upper()}",
        estado=EstadoCaso.CON_CONSENTIMIENTO,
        especialista_id=especialista.id,
    )
    session.add(otro_caso)
    session.commit()

    items, total = repo.list_casos(especialista_id=especialista.id, page=1, size=10)
    assert total >= 2
    assert any(c.id == caso.id for c in items)
    assert any(c.id == otro_caso.id for c in items)

    filtrados, total_filtrados = repo.list_casos(
        estado=EstadoCaso.CON_CONSENTIMIENTO.value, page=1, size=10
    )
    assert total_filtrados >= 1
    assert all(
        (c.estado.value if hasattr(c.estado, "value") else c.estado)
        == EstadoCaso.CON_CONSENTIMIENTO.value
        for c in filtrados
    )

    # get_consentimiento
    assert repo.get_consentimiento(otro_caso.id) is None
    consentimiento = Consentimiento(
        caso_id=otro_caso.id,
        version="1.0",
        alcance={"evaluacion": True},
        aceptado_por=AceptadoPor.PERSONA,
    )
    session.add(consentimiento)
    session.commit()
    cons_encontrado = repo.get_consentimiento(otro_caso.id)
    assert cons_encontrado is not None
    assert cons_encontrado.caso_id == otro_caso.id

    # list_historial ordenado cronológicamente
    t0 = datetime.now(UTC) - timedelta(minutes=10)
    t1 = datetime.now(UTC) - timedelta(minutes=5)
    h2 = CasoHistorial(
        caso_id=otro_caso.id,
        estado_origen=EstadoCaso.REGISTRADO,
        estado_destino=EstadoCaso.CON_CONSENTIMIENTO,
        usuario_id=especialista.id,
        timestamp=t1,
    )
    h1 = CasoHistorial(
        caso_id=otro_caso.id,
        estado_origen=None,
        estado_destino=EstadoCaso.REGISTRADO,
        usuario_id=especialista.id,
        timestamp=t0,
    )
    session.add_all([h2, h1])
    session.commit()

    historial = repo.list_historial(otro_caso.id)
    assert len(historial) == 2
    assert historial[0].id == h1.id
    assert historial[1].id == h2.id


def test_perfiles_repo_consultas(session, seeded_db) -> None:
    caso = seeded_db["caso"]
    especialista = seeded_db["especialista"]
    repo = PerfilesRepo(session)

    assert repo.get_by_id(uuid4()) is None
    assert repo.get_latest_by_caso(caso.id) is None
    assert repo.list_by_caso(caso.id) == []

    p1 = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": {"valor": 70}},
        aprobado=False,
    )
    p2 = PerfilFuncional(
        caso_id=caso.id,
        version=2,
        dimensiones={"atencion": {"valor": 85}},
        aprobado=True,
        aprobado_por=especialista.id,
    )
    session.add_all([p1, p2])
    session.commit()

    por_id = repo.get_by_id(p1.id)
    assert por_id is not None
    assert por_id.version == 1

    latest = repo.get_latest_by_caso(caso.id)
    assert latest is not None
    assert latest.id == p2.id
    assert latest.version == 2

    lista = repo.list_by_caso(caso.id)
    assert [p.version for p in lista] == [2, 1]


def test_backup_service_y_worker(tmp_path: Path, monkeypatch) -> None:
    # 404 si el script no existe
    with pytest.raises(InclulabError) as exc_missing_script:
        backup_service.ejecutar_respaldo(
            backup_dir=tmp_path,
            script_path=tmp_path / "no_existe.sh",
        )
    assert exc_missing_script.value.status_code == 404

    script = tmp_path / "backup.sh"
    script.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

    # 500 si subprocess falla en ejecutar_respaldo
    monkeypatch.setattr(
        "app.services.backup_service.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout="", stderr="pg_dump error"),
    )
    with pytest.raises(InclulabError) as exc_fail_backup:
        backup_service.ejecutar_respaldo(backup_dir=tmp_path, script_path=script)
    assert exc_fail_backup.value.status_code == 500

    # Éxito en ejecutar_respaldo y backup_worker.run_once
    dump_gpg = tmp_path / "inclulab_20261130.dump.gpg"
    dump_gpg.write_bytes(b"encrypted-data")
    monkeypatch.setattr(
        "app.services.backup_service.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="ok", stderr=""),
    )
    res_backup = backup_service.ejecutar_respaldo(backup_dir=tmp_path, script_path=script)
    assert res_backup["status"] == "ok"
    assert res_backup["archivo"] == str(dump_gpg)

    res_worker = backup_worker.run_once(backup_dir=tmp_path, script_path=script)
    assert res_worker["status"] == "ok"

    # restaurar_respaldo: 404 si no existe archivo
    with pytest.raises(InclulabError) as exc_missing_file:
        backup_service.restaurar_respaldo(tmp_path / "missing.dump.gpg")
    assert exc_missing_file.value.status_code == 404

    # restaurar_respaldo: 404 si passphrase_file no existe
    with pytest.raises(InclulabError) as exc_missing_pass:
        backup_service.restaurar_respaldo(
            dump_gpg, passphrase_file=tmp_path / "no_pass.txt"
        )
    assert exc_missing_pass.value.status_code == 404

    # restaurar_respaldo: 500 si subprocess falla
    monkeypatch.setattr(
        "app.services.backup_service.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=1, stdout="", stderr="gpg error"),
    )
    with pytest.raises(InclulabError) as exc_fail_restore:
        backup_service.restaurar_respaldo(dump_gpg)
    assert exc_fail_restore.value.status_code == 500

    # restaurar_respaldo: éxito
    monkeypatch.setattr(
        "app.services.backup_service.subprocess.run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="restored", stderr=""),
    )
    res_restore = backup_service.restaurar_respaldo(dump_gpg)
    assert res_restore["status"] == "ok"
    assert res_restore["restaurado"] is True


def test_compatibilidad_worker_recalcular_para_perfil(session, seeded_db, monkeypatch) -> None:
    caso = seeded_db["caso"]
    especialista = seeded_db["especialista"]

    # 404 si perfil no existe
    with pytest.raises(InclulabError) as exc_not_found:
        compatibilidad_worker.recalcular_para_perfil(
            db=session, perfil_id=uuid4(), usuario=especialista
        )
    assert exc_not_found.value.status_code == 404

    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"atencion": {"valor": 80}, "memoria": {"valor": 75}},
        aprobado=True,
        aprobado_por=especialista.id,
    )
    puesto_borrador = Puesto(
        codigo=f"PST-BORR-{uuid4().hex[:6]}",
        nombre="Puesto Borrador",
        demandas={"atencion": 60},
        estado=EstadoPuesto.BORRADOR,
    )
    session.add_all([perfil, puesto_borrador])
    session.commit()

    captured_requests: list[CompatibilidadCalcularRequest] = []
    from app.services import compatibilidad_service

    original_calcular = compatibilidad_service.calcular

    def spy_calcular(db, payload: CompatibilidadCalcularRequest, usuario):
        captured_requests.append(payload)
        return original_calcular(db=db, payload=payload, usuario=usuario)

    monkeypatch.setattr(compatibilidad_worker.compatibilidad_service, "calcular", spy_calcular)

    resultados = compatibilidad_worker.recalcular_para_perfil(
        db=session,
        perfil_id=perfil.id,
        usuario=especialista,
        con_ajustes=True,
    )

    assert len(resultados) >= 1
    assert all(isinstance(r, CompatibilidadCalcularResponse) for r in resultados)
    assert all(isinstance(req, CompatibilidadCalcularRequest) for req in captured_requests)
    assert all(req.perfil_id == perfil.id and req.con_ajustes is True for req in captured_requests)
    assert all(0 <= r.puntaje <= 100 for r in resultados)
