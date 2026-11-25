"""Esquema inicial: 22 tablas, índices, GIN, FTS y triggers.

Revision ID: 0001
Revises:
Create Date: 2026-11-25

Crea el esquema base sin columna version en ficha_funcional/perfil_funcional
ni tabla contenido_version (añadidas en 0002).
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ROLES = ("especialista", "coordinador", "admin")
ESTADOS_CASO = (
    "Registrado",
    "Con consentimiento",
    "En evaluación",
    "Perfil aprobado",
    "Informe aprobado",
    "Entrega",
    "Revocado",
)


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "pgcrypto"')

    # --- usuario ---
    op.create_table(
        "usuario",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("rol", sa.String(20), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("two_factor_secret", sa.String(255), nullable=True),
        sa.Column("intentos_fallidos", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("bloqueado_hasta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_usuario_email"),
        sa.CheckConstraint(
            "rol IN ('especialista', 'coordinador', 'admin')",
            name="ck_usuario_rol",
        ),
        sa.CheckConstraint("intentos_fallidos >= 0", name="ck_usuario_intentos_fallidos"),
    )
    op.create_index("ix_usuario_email", "usuario", ["email"], unique=True)
    op.create_index("ix_usuario_rol", "usuario", ["rol"])
    op.create_index("ix_usuario_activo", "usuario", ["activo"])
    op.execute(
        "CREATE INDEX ix_usuario_bloqueado_hasta ON usuario (bloqueado_hasta) "
        "WHERE bloqueado_hasta IS NOT NULL"
    )

    # --- sesion ---
    op.create_table(
        "sesion",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(255), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuario.id"], name="fk_sesion_usuario"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash", name="uq_sesion_token_hash"),
    )
    op.create_index("ix_sesion_usuario_id", "sesion", ["usuario_id"])
    op.create_index("ix_sesion_token_hash", "sesion", ["token_hash"], unique=True)
    op.execute(
        "CREATE INDEX ix_sesion_expira_en_activo ON sesion (expira_en) WHERE activo = true"
    )

    # --- caso ---
    op.create_table(
        "caso",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("codigo_seudonimo", sa.String(50), nullable=False),
        sa.Column("estado", sa.String(30), server_default="Registrado", nullable=False),
        sa.Column("especialista_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["especialista_id"], ["usuario.id"], name="fk_caso_especialista"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo_seudonimo", name="uq_caso_codigo_seudonimo"),
        sa.CheckConstraint(
            "estado IN ("
            "'Registrado', 'Con consentimiento', 'En evaluación', "
            "'Perfil aprobado', 'Informe aprobado', 'Entrega', 'Revocado')",
            name="ck_caso_estado",
        ),
    )
    op.create_index("ix_caso_codigo_seudonimo", "caso", ["codigo_seudonimo"], unique=True)
    op.create_index("ix_caso_estado", "caso", ["estado"])
    op.create_index("ix_caso_especialista_id", "caso", ["especialista_id"])
    op.create_index("ix_caso_updated_at", "caso", ["updated_at"])

    # --- caso_historial ---
    op.create_table(
        "caso_historial",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("estado_origen", sa.String(30), nullable=True),
        sa.Column("estado_destino", sa.String(30), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("detalle", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_caso_historial_caso"),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuario.id"], name="fk_caso_historial_usuario"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_caso_historial_caso_id", "caso_historial", ["caso_id"])
    op.create_index("ix_caso_historial_timestamp", "caso_historial", ["timestamp"])

    # --- consentimiento ---
    op.create_table(
        "consentimiento",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.String(20), nullable=False),
        sa.Column("alcance", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("aceptado_por", sa.String(20), nullable=False),
        sa.Column("aceptado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("revocado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("tipo_documento", sa.String(30), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_consentimiento_caso"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("caso_id", name="uq_consentimiento_caso_id"),
        sa.CheckConstraint(
            "aceptado_por IN ('persona', 'representante')",
            name="ck_consentimiento_aceptado_por",
        ),
        sa.CheckConstraint(
            "tipo_documento IS NULL OR tipo_documento IN "
            "('texto', 'lectura_facil', 'audio', 'video_lsec')",
            name="ck_consentimiento_tipo_documento",
        ),
    )
    op.create_index("ix_consentimiento_caso_id", "consentimiento", ["caso_id"], unique=True)
    op.execute(
        "CREATE INDEX ix_consentimiento_revocado_en ON consentimiento (revocado_en) "
        "WHERE revocado_en IS NOT NULL"
    )

    # --- ficha_funcional (sin version; se agrega en 0002) ---
    op.create_table(
        "ficha_funcional",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("datos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_ficha_funcional_caso"),
        sa.ForeignKeyConstraint(["created_by"], ["usuario.id"], name="fk_ficha_funcional_created_by"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("jsonb_typeof(datos) = 'object'", name="ck_ficha_funcional_datos_object"),
    )
    op.create_index("ix_ficha_funcional_caso_id", "ficha_funcional", ["caso_id"])
    op.execute(
        "CREATE INDEX ix_ficha_funcional_datos_gin ON ficha_funcional USING GIN (datos)"
    )
    # Full-text search spanish sobre datos CIF (RF-07).
    op.execute(
        "CREATE INDEX ix_ficha_funcional_datos_fts ON ficha_funcional "
        "USING GIN (to_tsvector('spanish', datos::text))"
    )

    # --- factor_entorno ---
    op.create_table(
        "factor_entorno",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("ficha_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("codigo", sa.String(50), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["ficha_id"], ["ficha_funcional.id"], name="fk_factor_entorno_ficha"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "tipo IN ('facilitador', 'barrera')",
            name="ck_factor_entorno_tipo",
        ),
    )
    op.create_index("ix_factor_entorno_ficha_id", "factor_entorno", ["ficha_id"])

    # --- interes_laboral ---
    op.create_table(
        "interes_laboral",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("ficha_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("contenido", sa.Text(), nullable=False),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["ficha_id"], ["ficha_funcional.id"], name="fk_interes_laboral_ficha"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "tipo IN ('voz', 'texto', 'pictograma')",
            name="ck_interes_laboral_tipo",
        ),
    )
    op.create_index("ix_interes_laboral_ficha_id", "interes_laboral", ["ficha_id"])

    # --- pregunta_banco ---
    op.create_table(
        "pregunta_banco",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("fase", sa.String(20), nullable=False),
        sa.Column("texto_original", sa.Text(), nullable=False),
        sa.Column("dimension", sa.String(50), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "fase IN ('apertura', 'experiencia', 'situaciones', 'cierre')",
            name="ck_pregunta_banco_fase",
        ),
    )
    op.create_index("ix_pregunta_banco_fase", "pregunta_banco", ["fase"])
    op.create_index("ix_pregunta_banco_activo", "pregunta_banco", ["activo"])

    # --- entrevista ---
    op.create_table(
        "entrevista",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("estado", sa.String(20), server_default="pendiente", nullable=False),
        sa.Column("modalidad", sa.String(20), nullable=False),
        sa.Column("iniciada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("terminada_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_entrevista_caso"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'en_curso', 'completada', 'en_pausa')",
            name="ck_entrevista_estado",
        ),
        sa.CheckConstraint(
            "modalidad IN ('voz', 'texto', 'lectura_facil')",
            name="ck_entrevista_modalidad",
        ),
    )
    op.create_index("ix_entrevista_caso_id", "entrevista", ["caso_id"])
    op.create_index("ix_entrevista_estado", "entrevista", ["estado"])

    # --- entrevista_turno ---
    op.create_table(
        "entrevista_turno",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("entrevista_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("pregunta_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("respuesta_texto", sa.Text(), nullable=True),
        sa.Column("respuesta_audio_path", sa.String(500), nullable=True),
        sa.Column("transcript", sa.Text(), nullable=True),
        sa.Column("timestamp_inicio", sa.DateTime(timezone=True), nullable=False),
        sa.Column("timestamp_fin", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cita", sa.Text(), nullable=True),
        sa.Column("resumen", sa.Text(), nullable=True),
        sa.Column("correccion_usuario", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.ForeignKeyConstraint(["entrevista_id"], ["entrevista.id"], name="fk_entrevista_turno_entrevista"),
        sa.ForeignKeyConstraint(["pregunta_id"], ["pregunta_banco.id"], name="fk_entrevista_turno_pregunta"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_entrevista_turno_entrevista_id", "entrevista_turno", ["entrevista_id"])
    op.create_index("ix_entrevista_turno_timestamp_inicio", "entrevista_turno", ["timestamp_inicio"])

    # --- escenario ---
    op.create_table(
        "escenario",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("nombre", sa.String(100), nullable=False),
        sa.Column("instrucciones", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("duracion_seg", sa.Integer(), nullable=False),
        sa.Column("mediciones", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("reglas_seguridad", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("duracion_seg > 0", name="ck_escenario_duracion"),
    )
    op.create_index("ix_escenario_activo", "escenario", ["activo"])
    op.execute(
        "CREATE INDEX ix_escenario_instrucciones_gin ON escenario USING GIN (instrucciones)"
    )

    # --- estacion_jetson ---
    op.create_table(
        "estacion_jetson",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("nombre", sa.String(100), nullable=False),
        sa.Column("ip", sa.String(45), nullable=False),
        sa.Column("estado", sa.String(20), server_default="offline", nullable=False),
        sa.Column("ultimo_heartbeat", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version_agente", sa.String(30), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "estado IN ('online', 'offline')",
            name="ck_estacion_jetson_estado",
        ),
    )
    op.create_index("ix_estacion_jetson_estado", "estacion_jetson", ["estado"])
    op.create_index("ix_estacion_jetson_ultimo_heartbeat", "estacion_jetson", ["ultimo_heartbeat"])

    # --- estacion_ejecucion ---
    op.create_table(
        "estacion_ejecucion",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("escenario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("estacion_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("estado", sa.String(20), server_default="iniciada", nullable=False),
        sa.Column("consentimiento_video", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("video_path", sa.String(500), nullable=True),
        sa.Column("mediciones", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("iniciada_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("terminada_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_estacion_ejecucion_caso"),
        sa.ForeignKeyConstraint(["escenario_id"], ["escenario.id"], name="fk_estacion_ejecucion_escenario"),
        sa.ForeignKeyConstraint(["estacion_id"], ["estacion_jetson.id"], name="fk_estacion_ejecucion_estacion"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "estado IN ('iniciada', 'en_curso', 'completada', 'detenida')",
            name="ck_estacion_ejecucion_estado",
        ),
        sa.CheckConstraint(
            "(consentimiento_video = true) OR (video_path IS NULL)",
            name="ck_estacion_ejecucion_video_condicional",
        ),
    )
    op.create_index("ix_estacion_ejecucion_caso_id", "estacion_ejecucion", ["caso_id"])
    op.create_index("ix_estacion_ejecucion_estado", "estacion_ejecucion", ["estado"])

    # --- perfil_funcional (sin version; se agrega en 0002) ---
    op.create_table(
        "perfil_funcional",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dimensiones", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("texto_borrador", sa.Text(), nullable=True),
        sa.Column("aprobado", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("aprobado_por", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("aprobado_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_perfil_funcional_caso"),
        sa.ForeignKeyConstraint(["aprobado_por"], ["usuario.id"], name="fk_perfil_funcional_aprobado_por"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_perfil_funcional_caso_id", "perfil_funcional", ["caso_id"])
    op.create_index("ix_perfil_funcional_aprobado", "perfil_funcional", ["aprobado"])

    # --- puesto ---
    op.create_table(
        "puesto",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("codigo", sa.String(50), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("demandas", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("condiciones_entorno", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("fuente", sa.String(100), nullable=True),
        sa.Column("estado", sa.String(20), server_default="borrador", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("codigo", name="uq_puesto_codigo"),
        sa.CheckConstraint(
            "estado IN ('activo', 'borrador')",
            name="ck_puesto_estado",
        ),
    )
    op.create_index("ix_puesto_codigo", "puesto", ["codigo"], unique=True)
    op.create_index("ix_puesto_estado", "puesto", ["estado"])
    op.execute("CREATE INDEX ix_puesto_demandas_gin ON puesto USING GIN (demandas)")
    # Full-text search spanish (RF-07).
    op.execute(
        "CREATE INDEX ix_puesto_nombre_codigo_fts ON puesto "
        "USING GIN (to_tsvector('spanish', coalesce(nombre, '') || ' ' || coalesce(codigo, '')))"
    )

    # --- ajuste_razonable ---
    op.create_table(
        "ajuste_razonable",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("dimension", sa.String(50), nullable=False),
        sa.Column("limitacion", sa.String(100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=False),
        sa.Column("costo_estimado", sa.String(50), nullable=True),
        sa.Column("referencia", sa.String(200), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ajuste_razonable_dimension", "ajuste_razonable", ["dimension"])
    op.create_index("ix_ajuste_razonable_activo", "ajuste_razonable", ["activo"])

    # --- compatibilidad ---
    op.create_table(
        "compatibilidad",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("perfil_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("puesto_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("puntaje", sa.Integer(), nullable=False),
        sa.Column("con_ajustes", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("desglose", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("brechas", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("ajustes_sugeridos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("motivo_descarte", sa.Text(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["perfil_id"], ["perfil_funcional.id"], name="fk_compatibilidad_perfil"),
        sa.ForeignKeyConstraint(["puesto_id"], ["puesto.id"], name="fk_compatibilidad_puesto"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "puntaje >= 0 AND puntaje <= 100",
            name="ck_compatibilidad_puntaje_rango",
        ),
        # RF-35: exclusión de variables protegidas en desglose.
        sa.CheckConstraint(
            "NOT (desglose ?| ARRAY['edad', 'sexo', 'tipo_discapacidad', 'etnia'])",
            name="ck_compatibilidad_sin_variables_protegidas",
        ),
    )
    op.create_index("ix_compatibilidad_perfil_id", "compatibilidad", ["perfil_id"])
    op.execute(
        "CREATE INDEX ix_compatibilidad_puntaje_desc ON compatibilidad (puntaje DESC)"
    )

    # --- informe ---
    op.create_table(
        "informe",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("caso_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("perfil_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("estado", sa.String(20), server_default="borrador", nullable=False),
        sa.Column("contenido_html", sa.Text(), nullable=True),
        sa.Column("pdf_path", sa.String(500), nullable=True),
        sa.Column("aprobado_por", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("aprobado_en", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["caso_id"], ["caso.id"], name="fk_informe_caso"),
        sa.ForeignKeyConstraint(["perfil_id"], ["perfil_funcional.id"], name="fk_informe_perfil"),
        sa.ForeignKeyConstraint(["aprobado_por"], ["usuario.id"], name="fk_informe_aprobado_por"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "estado IN ('borrador', 'aprobado', 'entregado')",
            name="ck_informe_estado",
        ),
    )
    op.create_index("ix_informe_caso_id", "informe", ["caso_id"])
    op.create_index("ix_informe_estado", "informe", ["estado"])

    # --- auditoria ---
    op.create_table(
        "auditoria",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("accion", sa.String(50), nullable=False),
        sa.Column("entidad", sa.String(50), nullable=False),
        sa.Column("entidad_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("detalle", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuario.id"], name="fk_auditoria_usuario"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auditoria_timestamp", "auditoria", ["timestamp"])
    op.create_index("ix_auditoria_usuario_id", "auditoria", ["usuario_id"])
    op.create_index("ix_auditoria_entidad_entidad_id", "auditoria", ["entidad", "entidad_id"])
    op.execute("CREATE INDEX ix_auditoria_detalle_gin ON auditoria USING GIN (detalle)")

    # Inmutabilidad RF-41: bloquear UPDATE/DELETE.
    op.execute(
        """
        CREATE OR REPLACE FUNCTION fn_auditoria_inmutable()
        RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'auditoria es inmutable: solo se permite INSERT (RF-41)';
        END;
        $$ LANGUAGE plpgsql;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_auditoria_no_update
        BEFORE UPDATE ON auditoria
        FOR EACH ROW EXECUTE FUNCTION fn_auditoria_inmutable();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_auditoria_no_delete
        BEFORE DELETE ON auditoria
        FOR EACH ROW EXECUTE FUNCTION fn_auditoria_inmutable();
        """
    )

    # --- estadistica_agregada ---
    op.create_table(
        "estadistica_agregada",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("tipo", sa.String(50), nullable=False),
        sa.Column("periodo", sa.String(20), nullable=False),
        sa.Column("datos", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_estadistica_agregada_tipo_periodo",
        "estadistica_agregada",
        ["tipo", "periodo"],
    )
    op.execute(
        "CREATE INDEX ix_estadistica_agregada_datos_gin "
        "ON estadistica_agregada USING GIN (datos)"
    )

    # --- exportacion_csv ---
    op.create_table(
        "exportacion_csv",
        sa.Column("id", postgresql.UUID(as_uuid=True), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("periodo", sa.String(20), nullable=False),
        sa.Column("ruta_archivo", sa.String(500), nullable=False),
        sa.Column("filas_exportadas", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["usuario_id"], ["usuario.id"], name="fk_exportacion_csv_usuario"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("filas_exportadas >= 0", name="ck_exportacion_csv_filas"),
    )


def downgrade() -> None:
    op.drop_table("exportacion_csv")
    op.drop_index("ix_estadistica_agregada_datos_gin", table_name="estadistica_agregada")
    op.drop_index("ix_estadistica_agregada_tipo_periodo", table_name="estadistica_agregada")
    op.drop_table("estadistica_agregada")

    op.execute("DROP TRIGGER IF EXISTS trg_auditoria_no_delete ON auditoria")
    op.execute("DROP TRIGGER IF EXISTS trg_auditoria_no_update ON auditoria")
    op.execute("DROP FUNCTION IF EXISTS fn_auditoria_inmutable()")
    op.drop_index("ix_auditoria_detalle_gin", table_name="auditoria")
    op.drop_index("ix_auditoria_entidad_entidad_id", table_name="auditoria")
    op.drop_index("ix_auditoria_usuario_id", table_name="auditoria")
    op.drop_index("ix_auditoria_timestamp", table_name="auditoria")
    op.drop_table("auditoria")

    op.drop_index("ix_informe_estado", table_name="informe")
    op.drop_index("ix_informe_caso_id", table_name="informe")
    op.drop_table("informe")

    op.execute("DROP INDEX IF EXISTS ix_compatibilidad_puntaje_desc")
    op.drop_index("ix_compatibilidad_perfil_id", table_name="compatibilidad")
    op.drop_table("compatibilidad")

    op.drop_index("ix_ajuste_razonable_activo", table_name="ajuste_razonable")
    op.drop_index("ix_ajuste_razonable_dimension", table_name="ajuste_razonable")
    op.drop_table("ajuste_razonable")

    op.execute("DROP INDEX IF EXISTS ix_puesto_nombre_codigo_fts")
    op.execute("DROP INDEX IF EXISTS ix_puesto_demandas_gin")
    op.drop_index("ix_puesto_estado", table_name="puesto")
    op.drop_index("ix_puesto_codigo", table_name="puesto")
    op.drop_table("puesto")

    op.drop_index("ix_perfil_funcional_aprobado", table_name="perfil_funcional")
    op.drop_index("ix_perfil_funcional_caso_id", table_name="perfil_funcional")
    op.drop_table("perfil_funcional")

    op.drop_index("ix_estacion_ejecucion_estado", table_name="estacion_ejecucion")
    op.drop_index("ix_estacion_ejecucion_caso_id", table_name="estacion_ejecucion")
    op.drop_table("estacion_ejecucion")

    op.drop_index("ix_estacion_jetson_ultimo_heartbeat", table_name="estacion_jetson")
    op.drop_index("ix_estacion_jetson_estado", table_name="estacion_jetson")
    op.drop_table("estacion_jetson")

    op.execute("DROP INDEX IF EXISTS ix_escenario_instrucciones_gin")
    op.drop_index("ix_escenario_activo", table_name="escenario")
    op.drop_table("escenario")

    op.drop_index("ix_entrevista_turno_timestamp_inicio", table_name="entrevista_turno")
    op.drop_index("ix_entrevista_turno_entrevista_id", table_name="entrevista_turno")
    op.drop_table("entrevista_turno")

    op.drop_index("ix_entrevista_estado", table_name="entrevista")
    op.drop_index("ix_entrevista_caso_id", table_name="entrevista")
    op.drop_table("entrevista")

    op.drop_index("ix_pregunta_banco_activo", table_name="pregunta_banco")
    op.drop_index("ix_pregunta_banco_fase", table_name="pregunta_banco")
    op.drop_table("pregunta_banco")

    op.drop_index("ix_interes_laboral_ficha_id", table_name="interes_laboral")
    op.drop_table("interes_laboral")

    op.drop_index("ix_factor_entorno_ficha_id", table_name="factor_entorno")
    op.drop_table("factor_entorno")

    op.execute("DROP INDEX IF EXISTS ix_ficha_funcional_datos_fts")
    op.execute("DROP INDEX IF EXISTS ix_ficha_funcional_datos_gin")
    op.drop_index("ix_ficha_funcional_caso_id", table_name="ficha_funcional")
    op.drop_table("ficha_funcional")

    op.execute("DROP INDEX IF EXISTS ix_consentimiento_revocado_en")
    op.drop_index("ix_consentimiento_caso_id", table_name="consentimiento")
    op.drop_table("consentimiento")

    op.drop_index("ix_caso_historial_timestamp", table_name="caso_historial")
    op.drop_index("ix_caso_historial_caso_id", table_name="caso_historial")
    op.drop_table("caso_historial")

    op.drop_index("ix_caso_updated_at", table_name="caso")
    op.drop_index("ix_caso_especialista_id", table_name="caso")
    op.drop_index("ix_caso_estado", table_name="caso")
    op.drop_index("ix_caso_codigo_seudonimo", table_name="caso")
    op.drop_table("caso")

    op.execute("DROP INDEX IF EXISTS ix_sesion_expira_en_activo")
    op.drop_index("ix_sesion_token_hash", table_name="sesion")
    op.drop_index("ix_sesion_usuario_id", table_name="sesion")
    op.drop_table("sesion")

    op.execute("DROP INDEX IF EXISTS ix_usuario_bloqueado_hasta")
    op.drop_index("ix_usuario_activo", table_name="usuario")
    op.drop_index("ix_usuario_rol", table_name="usuario")
    op.drop_index("ix_usuario_email", table_name="usuario")
    op.drop_table("usuario")
