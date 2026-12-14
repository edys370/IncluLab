"""Schemas Pydantic de autenticación, usuarios y 2FA (RF-01, RF-40)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str
    rol: str | None = None


class UsuarioBrief(BaseModel):
    id: UUID
    email: str
    rol: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    usuario: UsuarioBrief


class TwoFactorVerifyRequest(BaseModel):
    token: str = Field(..., min_length=6, max_length=10)


class TwoFactorVerifyResponse(BaseModel):
    valido: bool


class UsuarioAdminItem(BaseModel):
    id: UUID
    email: str
    rol: str
    activo: bool
    created_at: datetime | None = None
    two_factor_uri: str | None = None


class UsuarioCreateRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    rol: str
    two_factor: bool = False


class UsuarioPatchRequest(BaseModel):
    activo: bool | None = None
    rol: str | None = None


class UsuarioPatchResponse(BaseModel):
    usuario_id: UUID
    activo: bool
    sesiones_cerradas: int
