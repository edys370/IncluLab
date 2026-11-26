"""Router de autenticación, 2FA para admin y cierre de sesión (RF-01, RNF-07)."""

from fastapi import APIRouter, Depends, status

from app.core.deps import get_current_user, get_db, require_role
from app.schemas.usuario import (
    LoginRequest,
    LoginResponse,
    TwoFactorVerifyRequest,
    TwoFactorVerifyResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Iniciar sesión",
)
def login(payload: LoginRequest, db=Depends(get_db)):
    """Autentica al usuario, valida bloqueo por 5 intentos y retorna token JWT."""
    return auth_service.login(db=db, payload=payload)


@router.post(
    "/2fa/verify",
    response_model=TwoFactorVerifyResponse,
    status_code=status.HTTP_200_OK,
    summary="Verificar código 2FA (solo admin)",
)
def verify_2fa(
    payload: TwoFactorVerifyRequest,
    current_user=Depends(require_role("admin")),
    db=Depends(get_db),
):
    """Verifica el token TOTP de segundo factor para administradores."""
    return auth_service.verify_2fa(db=db, usuario=current_user, token=payload.token)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Cerrar sesión",
)
def logout(
    current_user=Depends(get_current_user),
    db=Depends(get_db),
):
    """Revoca la sesión activa del usuario autenticado."""
    auth_service.logout(db=db, usuario=current_user)
