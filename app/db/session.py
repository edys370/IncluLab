"""Engine, session factory y dependencia get_db."""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlmodel import Session, create_engine

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://inclulab:inclulab@localhost:5432/inclulab",
)

engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    pool_pre_ping=True,
)

session_factory = Session


def get_db() -> Generator[Session, None, None]:
    """Yield una sesión SQLModel y la cierra al finalizar."""
    with Session(engine) as session:
        yield session
