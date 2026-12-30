"""Dependencias FastAPI de autenticación JWT y autorización RBAC."""

from collections.abc import Callable
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise AppError("UNAUTHORIZED", "Autenticación requerida.", 401)

    payload = decode_token(credentials.credentials, expected_type="access")
    user_id = int(payload["sub"])
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise AppError("UNAUTHORIZED", "Usuario no encontrado o inactivo.", 401)
    return user


def user_permission_codes(user: User) -> set[str]:
    return {perm.code for perm in user.role.permissions}


def require_permission(permission_code: str) -> Callable[[User], User]:
    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if permission_code not in user_permission_codes(current_user):
            raise AppError(
                "FORBIDDEN",
                f"No tiene permisos suficientes ({permission_code}).",
                403,
            )
        return current_user

    return dependency
