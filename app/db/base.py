"""SQLModel metadata base compartida por todos los modelos."""

from sqlmodel import SQLModel

# Alias explícito para Alembic y imports de modelos.
Base = SQLModel
metadata = SQLModel.metadata
