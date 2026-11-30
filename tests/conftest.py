# tests/conftest.py (propiedad T4 - FIXTURES CONGELADAS)
# T4 define y CONGELA los siguientes fixtures. T2 y T3 deben usar estos nombres exactamente;
# no pueden redefinirlos en tests/conftest.py. Si necesitan fixtures adicionales,
# crean conftest.py local en su subdirectorio.

import os
from collections.abc import Callable, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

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
    session_local = sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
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
    from app.db.session import get_db
    from app.main import app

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
    from app.core.security import get_password_hash
    from app.models.caso import Caso, CasoHistorial, Consentimiento
    from app.models.entrevista import Entrevista, EntrevistaTurno, PreguntaBanco
    from app.models.estacion import Escenario, EstacionEjecucion, EstacionJetson
    from app.models.ficha import FactorEntorno, FichaFuncional, InteresLaboral
    from app.models.informe import Auditoria, EstadisticaAgregada, ExportacionCSV, Informe
    from app.models.perfil import PerfilFuncional
    from app.models.puesto import AjusteRazonable, Compatibilidad, Puesto
    from app.models.usuario import Sesion, Usuario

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
    is_postgres = session.bind is not None and session.bind.dialect.name == "postgresql"
    if is_postgres:
        session.execute(text("ALTER TABLE auditoria DISABLE TRIGGER USER"))
    try:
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
    finally:
        if is_postgres:
            session.execute(text("ALTER TABLE auditoria ENABLE TRIGGER USER"))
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
