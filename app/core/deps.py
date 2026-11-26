"""FastAPI dependencies: get_db and role-based access scaffolding."""
from fastapi import Depends, HTTPException, status
from app.db.session import get_db


def get_current_user():
    """Devuelve el usuario autenticado (placeholder; T3 completa la lógica real)."""
    return {"id": None, "email": None, "rol": None}


def require_role(allowed_roles: list[str]):
    """Dependency factory: permite solo roles indicados (placeholder para tests)."""
    def checker(current_user=Depends(get_current_user)):
        if current_user.get("rol") not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="rol_no_autorizado")
        return current_user
    return checker