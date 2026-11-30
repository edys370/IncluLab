"""Tests de migración Alembic downgrade desde head hacia base."""

from __future__ import annotations

import io
import re

from alembic.config import Config

from alembic import command
from tests.integration.migrations.test_alembic_upgrade import TABLAS_ESPERADAS


def test_alembic_downgrade_head_to_base_sql_revierte_tablas(alembic_config: Config) -> None:
    """Verifica en modo SQL offline que downgrade head:base revierte todas las tablas."""
    buffer = io.StringIO()
    alembic_config.output_buffer = buffer

    command.downgrade(alembic_config, "head:base", sql=True)
    sql = buffer.getvalue()

    assert sql.strip(), "El SQL generado por alembic downgrade head:base no debe estar vacío"

    for tabla in TABLAS_ESPERADAS:
        patron = rf"DROP TABLE\s+(?:IF EXISTS\s+)?(?:public\.)?\"?{re.escape(tabla)}\"?"
        assert re.search(patron, sql, flags=re.IGNORECASE), (
            f"Falta DROP TABLE para '{tabla}' en SQL de downgrade"
        )

    assert re.search(
        r"ALTER TABLE\s+ficha_funcional\s+DROP COLUMN\s+version\b",
        sql,
        flags=re.IGNORECASE,
    )
    assert re.search(
        r"ALTER TABLE\s+perfil_funcional\s+DROP COLUMN\s+version\b",
        sql,
        flags=re.IGNORECASE,
    )
