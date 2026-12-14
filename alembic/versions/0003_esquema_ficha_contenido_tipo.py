"""Permite tipo 'esquema_ficha' en contenido_version (RF-11, RF-42).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(
        "ck_contenido_version_tipo", "contenido_version", type_="check"
    )
    op.create_check_constraint(
        "ck_contenido_version_tipo",
        "contenido_version",
        "tipo IN ('pregunta', 'rubrica', 'escenario', 'puesto', 'ajuste', 'peso', 'esquema_ficha')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_contenido_version_tipo", "contenido_version", type_="check"
    )
    op.create_check_constraint(
        "ck_contenido_version_tipo",
        "contenido_version",
        "tipo IN ('pregunta', 'rubrica', 'escenario', 'puesto', 'ajuste', 'peso')",
    )
