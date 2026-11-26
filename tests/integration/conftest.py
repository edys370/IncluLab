"""Fixtures de inicialización de esquema SQLite/Postgres para tests de integración."""

import pytest
from sqlmodel import SQLModel

import app.models  # noqa: F401


@pytest.fixture(scope="session", autouse=True)
def create_test_tables(engine):
    """Crea todas las tablas SQLModel en el engine de tests."""
    SQLModel.metadata.create_all(engine)
    yield
    SQLModel.metadata.drop_all(engine)
