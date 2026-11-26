"""Application configuration from environment variables (Pydantic Settings)."""
import os
from typing import Any, Dict

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+pysqlite:///./inclulab.db"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    SECRET_KEY: str = "dev-secret-change-me"
    SECRET_KEY_FILE: str | None = None
    DB_PASSWORD: str | None = None
    GPG_PASSPHRASE_FILE: str | None = None
    PROJECT_NAME: str = "INCLULAB-AI"
    VERSION: str = "0.1.0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()

# Cargado opcional de SECRET_KEY desde archivo (Docker secret)
if settings.SECRET_KEY_FILE:
    try:
        with open(settings.SECRET_KEY_FILE, "r") as f:
            settings.SECRET_KEY = f.read().strip()
    except FileNotFoundError:
        pass

class Config:
    DATABASE_URL = settings.DATABASE_URL
    OLLAMA_BASE_URL = settings.OLLAMA_BASE_URL
    SECRET_KEY = settings.SECRET_KEY
    PROJECT_NAME = settings.PROJECT_NAME