"""Tests unitarios de seguridad 2FA, flujo coordinador, ayuda, lectura fácil y purga (RF-01, RF-04, RF-05, RF-17, RF-38)."""

from datetime import UTC, datetime

from sqlmodel import select

from app.core.security import generate_totp, get_password_hash, verify_totp
from app.models.entrevista import Entrevista, EntrevistaTurno
from app.models.ficha import FactorEntorno, FichaFuncional, InteresLaboral
from app.models.informe import Auditoria
from app.models.perfil import PerfilFuncional
from app.models.usuario import Usuario
from app.schemas.caso import CasoCreate
from app.schemas.consentimiento import ConsentimientoCreate
from app.schemas.entrevista import AyudaRequest, EntrevistaIniciarRequest, TurnoCreateRequest
from app.schemas.usuario import UsuarioCreateRequest
from app.services import (
    admin_service,
    caso_service,
    entrevista_service,
    informe_service,
)


def test_crear_usuario_2fa_genera_secreto_aleatorio_y_uri(session, seeded_db) -> None:
    admin = seeded_db["admin"]

    u1 = admin_service.crear_usuario(
        session,
        UsuarioCreateRequest(
            email="esp_2fa_1@inclulab.local",
            password="Password123!",
            rol="especialista",
            two_factor=True,
        ),
        admin,
    )
    u2 = admin_service.crear_usuario(
        session,
        UsuarioCreateRequest(
            email="esp_2fa_2@inclulab.local",
            password="Password123!",
            rol="especialista",
            two_factor=True,
        ),
        admin,
    )

    db_u1 = session.get(Usuario, u1.id)
    db_u2 = session.get(Usuario, u2.id)
    assert db_u1 is not None and db_u1.two_factor_secret is not None
    assert db_u2 is not None and db_u2.two_factor_secret is not None
    assert db_u1.two_factor_secret != "JBSWY3DPEHPK3PXP"
    assert db_u2.two_factor_secret != "JBSWY3DPEHPK3PXP"
    assert db_u1.two_factor_secret != db_u2.two_factor_secret

    assert u1.two_factor_uri is not None
    assert u1.two_factor_uri.startswith("otpauth://totp/")
    assert f"secret={db_u1.two_factor_secret}" in u1.two_factor_uri

    # El secreto generado es Base32 válido para TOTP
    code = generate_totp(db_u1.two_factor_secret)
    assert verify_totp(db_u1.two_factor_secret, code) is True


def test_listar_especialistas_activos_filtra_rol_y_estado(session, seeded_db) -> None:
    esp_inactivo = Usuario(
        email="inactivo@inclulab.local",
        password_hash=get_password_hash("testpass123"),
        rol="especialista",
        activo=False,
    )
    session.add(esp_inactivo)
    session.commit()

    especialistas = caso_service.listar_especialistas_activos(session)
    emails = {e.email for e in especialistas}
    assert "especialista@inclulab.local" in emails
    assert "inactivo@inclulab.local" not in emails
    assert "coordinador@inclulab.local" not in emails
    assert "admin@inclulab.local" not in emails


def test_ayudas_pendientes_y_atender(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]
    ent = entrevista_service.iniciar_entrevista(
        session,
        caso.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )

    resp = entrevista_service.solicitar_ayuda(
        session,
        ent.entrevista_id,
        AyudaRequest(mensaje="Necesito pausa"),
        esp,
    )
    assert resp.enviado is True
    assert resp.alerta_id is not None

    pendientes = entrevista_service.listar_ayudas_pendientes()
    ids = [a.alerta_id for a in pendientes]
    assert resp.alerta_id in ids

    atendida = entrevista_service.atender_ayuda(session, resp.alerta_id, esp)
    assert atendida.atendida is True
    assert atendida.atendida_en is not None

    pendientes_despues = entrevista_service.listar_ayudas_pendientes()
    assert resp.alerta_id not in [a.alerta_id for a in pendientes_despues]


def test_informe_lectura_facil_y_pdf(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso = seeded_db["caso"]

    perfil = PerfilFuncional(
        caso_id=caso.id,
        version=1,
        dimensiones={"comunicacion": 2, "atencion": 3},
        texto_borrador="Perfil de prueba para lectura fácil.",
        aprobado_por=esp.id,
    )
    session.add(perfil)
    session.commit()

    informe = informe_service.obtener_informe(session, caso.id, esp)
    assert informe.contenido_lectura_facil_html is not None
    assert "Lectura Fácil" in informe.contenido_lectura_facil_html

    pdf_lf = informe_service.generar_pdf(session, caso.id, esp, formato="lectura_facil")
    assert "lectura_facil" in pdf_lf.pdf_path
    resolved = informe_service.obtener_pdf_path(session, caso.id, formato="lectura_facil")
    assert resolved.is_file()


def test_revocar_marca_eliminacion_y_purgar_casos_revocados(session, seeded_db) -> None:
    esp = seeded_db["especialista"]
    caso_activo = seeded_db["caso"]

    # Crear segundo caso que será revocado
    creado = caso_service.crear_caso(
        session,
        CasoCreate(nombre_completo="Persona Revocada", documento="0102030499"),
        esp,
    )
    caso_service.registrar_consentimiento(
        session,
        creado.id,
        ConsentimientoCreate(
            version="1.0",
            alcance={"texto": True},
            aceptado_por="persona",
        ),
        esp,
    )

    ent = entrevista_service.iniciar_entrevista(
        session,
        creado.id,
        EntrevistaIniciarRequest(modalidad="texto"),
        esp,
    )
    entrevista_service.registrar_turno(
        session,
        ent.entrevista_id,
        TurnoCreateRequest(
            pregunta_id=ent.primera_pregunta.pregunta_id,
            respuesta_texto="Texto sensible a purgar",
            timestamp_inicio=datetime.now(UTC),
        ),
        esp,
    )

    ficha = FichaFuncional(
        caso_id=creado.id,
        version=1,
        datos={"b110": 1},
        created_by=esp.id,
    )
    session.add(ficha)
    session.flush()
    session.add(
        FactorEntorno(
            ficha_id=ficha.id,
            codigo="e110",
            tipo="facilitador",
            descripcion="Apoyo técnico",
        )
    )
    session.add(
        InteresLaboral(
            ficha_id=ficha.id,
            tipo="interes",
            contenido="Archivo",
        )
    )
    session.commit()

    # Revocar consentimiento
    caso_service.revocar_consentimiento(session, creado.id, esp)
    aud = session.scalars(
        select(Auditoria).where(
            Auditoria.entidad == "caso",
            Auditoria.entidad_id == creado.id,
            Auditoria.accion == "revocar_consentimiento",
        )
    ).first()
    assert aud is not None
    assert aud.detalle is not None
    assert aud.detalle.get("marcado_eliminacion") is True

    # Purgar casos revocados
    purgados = caso_service.purgar_casos_revocados(session)
    assert purgados >= 1

    assert session.scalars(select(Entrevista).where(Entrevista.caso_id == creado.id)).first() is None
    assert session.scalars(
        select(EntrevistaTurno).where(EntrevistaTurno.entrevista_id == ent.entrevista_id)
    ).first() is None
    assert session.scalars(select(FichaFuncional).where(FichaFuncional.caso_id == creado.id)).first() is None
    assert session.scalars(select(FactorEntorno).where(FactorEntorno.ficha_id == ficha.id)).first() is None
    assert session.scalars(select(InteresLaboral).where(InteresLaboral.ficha_id == ficha.id)).first() is None

    # Caso activo no fue afectado
    assert session.get(type(caso_activo), caso_activo.id) is not None
