"""FastAPI dependencies: get_db, get_current_user y require_role."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlmodel import Session, select

from app.core.security import decode_token, hash_token
from app.db.session import get_db
from app.models.usuario import Sesion, Usuario

_MOCK_TOKENS = {
    "mock-token-especialista": "especialista",
    "mock-token-coordinador": "coordinador",
    "mock-token-admin": "admin",
}


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Usuario:
    """Resuelve el usuario autenticado desde Bearer JWT o token mock de tests."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="no_autenticado",
        )
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="no_autenticado",
        )

    if token in _MOCK_TOKENS:
        rol = _MOCK_TOKENS[token]
        user = db.scalars(
            select(Usuario).where(Usuario.rol == rol, Usuario.activo.is_(True))
        ).first()
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="usuario_no_encontrado",
            )
        return user

    payload = decode_token(token)
    if not payload or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token_invalido",
        )

    token_digest = hash_token(token)
    sesion = db.scalars(select(Sesion).where(Sesion.token_hash == token_digest)).first()
    if sesion is not None and not sesion.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="sesion_revocada",
        )

    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token_invalido",
        ) from exc

    user = db.get(Usuario, user_id)
    if user is None or not user.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="usuario_inactivo",
        )
    return user


def require_role(*allowed_roles: Any):
    """Dependency factory: exige que el usuario autenticado tenga uno de los roles permitidos."""
    roles: set[str] = set()
    for item in allowed_roles:
        if isinstance(item, (list, tuple, set, frozenset)):
            roles.update(str(r) for r in item)
        else:
            roles.add(str(item))

    def checker(current_user: Usuario = Depends(get_current_user)) -> Usuario:
        user_rol = (
            current_user.get("rol")
            if isinstance(current_user, dict)
            else getattr(current_user, "rol", None)
        )
        rol_val = user_rol.value if hasattr(user_rol, "value") else user_rol
        if rol_val not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="rol_no_autorizado",
            )
        return current_user

    return checker
