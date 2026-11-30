"""Fixtures locales para tests de migraciones Alembic."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from alembic.config import Config

WORKTREE_ROOT = Path(__file__).resolve().parents[3]
if str(WORKTREE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKTREE_ROOT))


@pytest.fixture
def alembic_config() -> Config:
    """Devuelve Config de Alembic apuntando a alembic.ini y script_location del worktree."""
    cfg = Config(str(WORKTREE_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(WORKTREE_ROOT / "alembic"))
    return cfg
