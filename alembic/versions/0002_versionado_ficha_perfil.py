"""Versionado de ficha, perfil y tabla contenido_version.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25

Agrega columna version a ficha_funcional y perfil_funcional.
Crea tabla contenido_version para versionado de contenido (RF-42, RNF-19).
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "ficha_funcional",
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
    )
    op.create_index("ix_ficha_funcional_version", "ficha_funcional", ["version"])

    op.add_column(
        "perfil_funcional",
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
    )

    op.create_table(
        "contenido_version",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("datos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "tipo IN ('pregunta', 'rubrica', 'escenario', 'puesto', 'ajuste', 'peso')",
            name="ck_contenido_version_tipo",
        ),
        sa.CheckConstraint("version >= 1", name="ck_contenido_version_version"),
    )
    op.create_index(
        "ix_contenido_version_tipo_version",
        "contenido_version",
        ["tipo", "version"],
    )
    op.create_index("ix_contenido_version_activo", "contenido_version", ["activo"])


def downgrade() -> None:
    op.drop_index("ix_contenido_version_activo", table_name="contenido_version")
    op.drop_index("ix_contenido_version_tipo_version", table_name="contenido_version")
    op.drop_table("contenido_version")

    op.drop_column("perfil_funcional", "version")

    op.drop_index("ix_ficha_funcional_version", table_name="ficha_funcional")
    op.drop_column("ficha_funcional", "version")
