"""Tests de migración Alembic upgrade hacia head (offline SQL y online PostgreSQL)."""

from __future__ import annotations

import io
import os
import re
import sys
from contextlib import contextmanager

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command

TABLAS_INICIALES = [
    "usuario",
    "sesion",
    "caso",
    "caso_historial",
    "consentimiento",
    "ficha_funcional",
    "factor_entorno",
    "interes_laboral",
    "pregunta_banco",
    "entrevista",
    "entrevista_turno",
    "escenario",
    "estacion_jetson",
    "estacion_ejecucion",
    "perfil_funcional",
    "puesto",
    "ajuste_razonable",
    "compatibilidad",
    "informe",
    "auditoria",
    "estadistica_agregada",
    "exportacion_csv",
]

TABLAS_ESPERADAS = [*TABLAS_INICIALES, "contenido_version"]

INDICES_GIN_ESPERADOS = [
    "ix_ficha_funcional_datos_gin",
    "ix_escenario_instrucciones_gin",
    "ix_puesto_demandas_gin",
    "ix_auditoria_detalle_gin",
    "ix_estadistica_agregada_datos_gin",
]

INDICES_FTS_SPANISH_ESPERADOS = [
    "ix_ficha_funcional_datos_fts",
    "ix_puesto_nombre_codigo_fts",
]


def test_alembic_upgrade_head_sql_genera_tablas_e_indices(alembic_config: Config) -> None:
    """Verifica en modo SQL offline que upgrade head crea las 23 tablas, GIN y FTS spanish."""
    buffer = io.StringIO()
    alembic_config.output_buffer = buffer

    command.upgrade(alembic_config, "head", sql=True)
    sql = buffer.getvalue()

    assert sql.strip(), "El SQL generado por alembic upgrade head no debe estar vacío"

    for tabla in TABLAS_ESPERADAS:
        patron = rf"CREATE TABLE\s+(?:public\.)?\"?{re.escape(tabla)}\"?\s*\("
        assert re.search(patron, sql, flags=re.IGNORECASE), (
            f"Falta CREATE TABLE para '{tabla}' en SQL de upgrade"
        )

    for indice_gin in INDICES_GIN_ESPERADOS:
        patron = rf"CREATE INDEX\s+{re.escape(indice_gin)}\b.*USING\s+GIN"
        assert re.search(patron, sql, flags=re.IGNORECASE), (
            f"Falta índice GIN '{indice_gin}' en SQL de upgrade"
        )

    for indice_fts in INDICES_FTS_SPANISH_ESPERADOS:
        patron = (
            rf"CREATE INDEX\s+{re.escape(indice_fts)}\b"
            r".*USING\s+GIN\s*\(\s*to_tsvector\('spanish'"
        )
        assert re.search(patron, sql, flags=re.IGNORECASE), (
            f"Falta índice FTS spanish '{indice_fts}' en SQL de upgrade"
        )

    assert re.search(
        r"ALTER TABLE\s+ficha_funcional\s+ADD COLUMN\s+version\b",
        sql,
        flags=re.IGNORECASE,
    )
    assert re.search(
        r"ALTER TABLE\s+perfil_funcional\s+ADD COLUMN\s+version\b",
        sql,
        flags=re.IGNORECASE,
    )


def test_alembic_upgrade_head_online_postgres(alembic_config: Config) -> None:
    """Si TEST_DATABASE_URL es PostgreSQL, ejecuta upgrade head online y verifica tablas."""
    test_db_url = os.getenv("TEST_DATABASE_URL", "")
    if not test_db_url.startswith("postgresql"):
        pytest.skip("TEST_DATABASE_URL no apunta a PostgreSQL")

    alembic_config.set_main_option("sqlalchemy.url", test_db_url)
    engine = create_engine(test_db_url)
    try:
        with engine.begin() as conn:
            conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            conn.execute(text("CREATE SCHEMA public"))

        command.upgrade(alembic_config, "head")
        tablas_existentes = set(inspect(engine).get_table_names())
    finally:
        engine.dispose()

    for tabla in TABLAS_ESPERADAS:
        assert tabla in tablas_existentes, f"Falta tabla '{tabla}' tras upgrade online"


def test_alembic_upgrade_online_limpia_esquema_antes_de_migrar(
    alembic_config: Config,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifica con mocks que el esquema public se reinicia antes de upgrade head."""
    test_db_url = "postgresql+psycopg://user:pass@localhost:5432/inclulab_test"
    monkeypatch.setenv("TEST_DATABASE_URL", test_db_url)

    eventos: list[tuple[str, object]] = []

    class FakeConn:
        def execute(self, statement: object) -> None:
            eventos.append(("sql", str(statement)))

    class FakeEngine:
        @contextmanager
        def begin(self):
            yield FakeConn()

        def dispose(self) -> None:
            eventos.append(("dispose", None))

    fake_engine = FakeEngine()

    class FakeInspector:
        def get_table_names(self) -> list[str]:
            return list(TABLAS_ESPERADAS)

    def fake_create_engine(url: str) -> FakeEngine:
        assert url == test_db_url
        return fake_engine

    def fake_inspect(engine: object) -> FakeInspector:
        eventos.append(("inspect", engine))
        return FakeInspector()

    def fake_upgrade(cfg: Config, revision: str) -> None:
        assert cfg is alembic_config
        eventos.append(("upgrade", revision))

    modulo_actual = sys.modules[__name__]
    monkeypatch.setattr(modulo_actual, "create_engine", fake_create_engine)
    monkeypatch.setattr(modulo_actual, "inspect", fake_inspect)
    monkeypatch.setattr(command, "upgrade", fake_upgrade)

    test_alembic_upgrade_head_online_postgres(alembic_config)

    assert eventos == [
        ("sql", "DROP SCHEMA IF EXISTS public CASCADE"),
        ("sql", "CREATE SCHEMA public"),
        ("upgrade", "head"),
        ("inspect", fake_engine),
        ("dispose", None),
    ]
