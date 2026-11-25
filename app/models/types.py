"""Helpers de columnas SQLAlchemy compartidos por los modelos."""

from __future__ import annotations

from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID


def uuid_pk() -> Column:
    """UUID primary key con gen_random_uuid()."""
    return Column(
        PGUUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=text("gen_random_uuid()"),
    )


def uuid_col(
    nullable: bool = False,
    foreign_key: Optional[str] = None,
    unique: bool = False,
) -> Column:
    """Columna UUID (FK o genérica)."""
    args = []
    if foreign_key:
        args.append(ForeignKey(foreign_key))
    return Column(PGUUID(as_uuid=True), *args, nullable=nullable, unique=unique)


def ts_now(nullable: bool = False) -> Column:
    """Timestamp con timezone y default now()."""
    return Column(
        DateTime(timezone=True),
        nullable=nullable,
        server_default=text("now()"),
    )


def ts_col(nullable: bool = True) -> Column:
    """Timestamp con timezone sin default."""
    return Column(DateTime(timezone=True), nullable=nullable)


def str_col(length: int, nullable: bool = False, unique: bool = False) -> Column:
    return Column(String(length), nullable=nullable, unique=unique)


def bool_col(default: bool = True, nullable: bool = False) -> Column:
    return Column(
        Boolean(),
        nullable=nullable,
        server_default=text("true" if default else "false"),
    )


def int_col(default: Optional[int] = None, nullable: bool = False) -> Column:
    kwargs = {"nullable": nullable}
    if default is not None:
        kwargs["server_default"] = text(str(default))
    return Column(Integer(), **kwargs)


def jsonb_col(nullable: bool = False) -> Column:
    return Column(JSONB, nullable=nullable)


def text_col(nullable: bool = False) -> Column:
    return Column(Text(), nullable=nullable)
