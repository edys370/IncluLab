# tests/conftest.py (propiedad T4 - FIXTURES CONGELADAS)
# T4 define y CONGELA los siguientes fixtures. T2 y T3 deben usar estos nombres exactamente;
# no pueden redefinirlos en tests/conftest.py. Si necesitan fixtures adicionales,
# crean conftest.py local en su subdirectorio.

import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from typing import Generator, Callable
from uuid import uuid4
from datetime import datetime, timedelta

# Configuración de base de datos para tests
# Por defecto usa SQLite en memoria para tests unitarios rápidos
# Para integración se puede sobreescribir con variable de entorno TEST_DATABASE_URL

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite+pysqlite:///:memory:"
)


@pytest.fixture(scope="session")
def engine():
    """
    Motor de base de datos para tests (SQLite en memoria o Postgres test).
    Scope session: se crea una vez por sesión de tests.
    """
    if TEST_DATABASE_URL.startswith("sqlite"):
        # SQLite en memoria con StaticPool para compartir conexión
        eng = create_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        # Habilitar FK en SQLite
        @event.listens_for(eng, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    else:
        # PostgreSQL para tests de integración
        eng = create_engine(TEST_DATABASE_URL)

    yield eng
    eng.dispose()


@pytest.fixture(scope="function")
def session(engine) -> Generator[Session, None, None]:
    """
    Sesión transaccional por test; rollback al final.
    Cada test obtiene una sesión limpia con transacción que se revierte.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session_local = sessionmaker(bind=connection, expire_on_commit=False)
    session = session_local()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture(scope="function")
def client(session: Session) -> Generator[TestClient, None, None]:
    """
    TestClient FastAPI con dependency override de get_db.
    Importa la app dinámicamente para evitar importaciones circulares.
    """
    from app.main import app
    from app.db.session import get_db

    def override_get_db():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> Callable[[str], dict]:
    """
    Factory: auth_headers(rol) -> headers con token simulado por rol.
    Roles válidos: 'especialista', 'coordinador', 'admin'
    """
    def _make_headers(rol: str) -> dict:
        # En tests unitarios/integración usamos un token mock simple
        # El token real se validaría en security.py
        tokens_mock = {
            "especialista": "mock-token-especialista",
            "coordinador": "mock-token-coordinador",
            "admin": "mock-token-admin",
        }
        token = tokens_mock.get(rol, "mock-token-default")
        return {"Authorization": f"Bearer {token}"}

    return _make_headers


@pytest.fixture
def seeded_db(session: Session):
    """
    Base con seed: 3 usuarios (especialista, coordinador, admin 2FA) y datos mínimos.
    Crea datos de prueba usando los modelos reales (importados dinámicamente).
    """
    from app.models.usuario import Usuario, Sesion
    from app.models.caso import Caso, CasoHistorial, Consentimiento
    from app.models.ficha import FichaFuncional, FactorEntorno, InteresLaboral
    from app.models.entrevista import Entrevista, EntrevistaTurno, PreguntaBanco
    from app.models.estacion import Escenario, EstacionJetson, EstacionEjecucion
    from app.models.perfil import PerfilFuncional
    from app.models.puesto import Puesto, AjusteRazonable, Compatibilidad
    from app.models.informe import Informe, Auditoria, EstadisticaAgregada, ExportacionCSV
    from app.core.security import get_password_hash

    # Limpiar tablas en orden inverso de dependencias
    for model in [
        ExportacionCSV, EstadisticaAgregada, Auditoria, Informe,
        Compatibilidad, AjusteRazonable, Puesto,
        PerfilFuncional,
        EstacionEjecucion, EstacionJetson, Escenario,
        EntrevistaTurno, Entrevista, PreguntaBanco,
        InteresLaboral, FactorEntorno, FichaFuncional,
        Consentimiento, CasoHistorial, Caso,
        Sesion, Usuario,
    ]:
        session.query(model).delete()
    session.commit()

    # Crear 3 usuarios base
    especialista = Usuario(
        email="especialista@inclulab.local",
        password_hash=get_password_hash("testpass123"),
        rol="especialista",
        activo=True,
    )
    coordinador = Usuario(
        email="coordinador@inclulab.local",
        password_hash=get_password_hash("testpass123"),
        rol="coordinador",
        activo=True,
    )
    admin = Usuario(
        email="admin@inclulab.local",
        password_hash=get_password_hash("testpass123"),
        rol="admin",
        activo=True,
        two_factor_secret="JBSWY3DPEHPK3PXP",  # Base32 para 2FA
    )
    session.add_all([especialista, coordinador, admin])
    session.commit()

    # Caso de prueba
    caso = Caso(
        codigo_seudonimo="CASO-TEST-001",
        estado="Con consentimiento",
        especialista_id=especialista.id,
    )
    session.add(caso)
    session.commit()

    # Consentimiento vigente
    consentimiento = Consentimiento(
        caso_id=caso.id,
        version="1.0",
        alcance={"texto": True, "audio": True, "video_lsec": True, "lectura_facil": True},
        aceptado_por="persona",
    )
    session.add(consentimiento)
    session.commit()

    # Banco de preguntas mínimo
    preguntas = [
        PreguntaBanco(fase="apertura", texto_original="Cuénteme sobre su día a día.", dimension="actividades_diarias", version=1, activo=True),
        PreguntaBanco(fase="experiencia", texto_original="¿Qué trabajos ha realizado antes?", dimension="experiencia_laboral", version=1, activo=True),
        PreguntaBanco(fase="situaciones", texto_original="Imagine que debe resolver un conflicto con un compañero.", dimension="resolucion_conflictos", version=1, activo=True),
        PreguntaBanco(fase="cierre", texto_original="¿Tiene alguna pregunta para nosotros?", dimension="cierre", version=1, activo=True),
    ]
    session.add_all(preguntas)
    session.commit()

    # Puesto de prueba
    puesto = Puesto(
        codigo="TEST-001",
        nombre="Auxiliar administrativo",
        demandas={"atencion": 3, "memoria": 2, "comunicacion": 3},
        condiciones_entorno={"ruido": "bajo", "iluminacion": "normal"},
        fuente="INCLULAB",
        estado="activo",
        version=1,
    )
    session.add(puesto)
    session.commit()

    # Ajuste razonable de prueba
    ajuste = AjusteRazonable(
        dimension="comunicacion",
        limitacion="dificultad_expresion_oral",
        descripcion="Uso de comunicador pictográfico",
        costo_estimado="bajo",
        referencia="JAN",
        activo=True,
    )
    session.add(ajuste)
    session.commit()

    # Escenario de prueba
    escenario = Escenario(
        nombre="Archivado documentos",
        instrucciones={"texto": "Archivar 10 documentos en carpetas correspondientes"},
        duracion_seg=300,
        mediciones={"tiempos": [], "repeticiones": 0, "aciertos": 0},
        version=1,
        activo=True,
    )
    session.add(escenario)
    session.commit()

    # Estación Jetson de prueba
    estacion = EstacionJetson(
        nombre="Estación Test 1",
        ip="192.168.1.100",
        estado="online",
        version_agente="1.0.0",
    )
    session.add(estacion)
    session.commit()

    yield {
        "especialista": especialista,
        "coordinador": coordinador,
        "admin": admin,
        "caso": caso,
        "consentimiento": consentimiento,
        "preguntas": preguntas,
        "puesto": puesto,
        "ajuste": ajuste,
        "escenario": escenario,
        "estacion": estacion,
    }

    # Cleanup final
    for model in [
        ExportacionCSV, EstadisticaAgregada, Auditoria, Informe,
        Compatibilidad, AjusteRazonable, Puesto,
        PerfilFuncional,
        EstacionEjecucion, EstacionJetson, Escenario,
        EntrevistaTurno, Entrevista, PreguntaBanco,
        InteresLaboral, FactorEntorno, FichaFuncional,
        Consentimiento, CasoHistorial, Caso,
        Sesion, Usuario,
    ]:
        session.query(model).delete()
    session.commit()


# Fixtures adicionales útiles para T2/T3 (pero definidas aquí para consistencia)

@pytest.fixture
def usuario_especialista(seeded_db):
    return seeded_db["especialista"]


@pytest.fixture
def usuario_coordinador(seeded_db):
    return seeded_db["coordinador"]


@pytest.fixture
def usuario_admin(seeded_db):
    return seeded_db["admin"]


@pytest.fixture
def caso_test(seeded_db):
    return seeded_db["caso"]


@pytest.fixture
def consentimiento_test(seeded_db):
    return seeded_db["consentimiento"]


@pytest.fixture
def pregunta_banco_test(seeded_db):
    return seeded_db["preguntas"]


@pytest.fixture
def puesto_test(seeded_db):
    return seeded_db["puesto"]


@pytest.fixture
def ajuste_test(seeded_db):
    return seeded_db["ajuste"]


@pytest.fixture
def escenario_test(seeded_db):
    return seeded_db["escenario"]


@pytest.fixture
def estacion_test(seeded_db):
    return seeded_db["estacion"]