"""Lógica de negocio de autenticación, rotación/revocación de refresh tokens y protección anti-fuerza bruta."""

from collections import defaultdict
from threading import Lock
import time

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.core.timezone import utc_now
from app.db.models import User
from app.modules.auth.schemas import TokenResponse, UserProfileOut


class LoginRateLimiter:
    """Rate limiter en memoria para intentos fallidos de login (10-security-specification.md)."""

    def __init__(self) -> None:
        self._attempts: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def check(self, key: str) -> None:
        settings = get_settings()
        now = time.monotonic()
        cutoff = now - settings.login_window_seconds
        with self._lock:
            recent = [t for t in self._attempts[key] if t > cutoff]
            self._attempts[key] = recent
            if len(recent) >= settings.login_max_attempts:
                raise AppError(
                    "TOO_MANY_LOGIN_ATTEMPTS",
                    "Demasiados intentos fallidos. Espere unos minutos antes de reintentar.",
                    429,
                )

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._attempts[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)


login_limiter = LoginRateLimiter()


def build_user_profile(user: User) -> UserProfileOut:
    perms = sorted(p.code for p in user.role.permissions)
    return UserProfileOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.code,
        role_name=user.role.name,
        permissions=perms,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
    )


def authenticate_user(
    db: Session, username_or_email: str, password: str, client_ip: str | None = None
) -> TokenResponse:
    identifier = username_or_email.strip().lower()
    rate_key = f"{client_ip or 'unknown'}:{identifier}"
    login_limiter.check(rate_key)

    user = db.scalar(
        select(User).where(
            or_(
                User.username.ilike(identifier),
                User.email.ilike(identifier),
            )
        )
    )

    if not user or not verify_password(password, user.password_hash):
        login_limiter.record_failure(rate_key)
        record_audit(
            db,
            user_id=user.id if user else None,
            action="LOGIN_FAILED",
            entity_type="users",
            entity_id=user.id if user else 0,
            new_values={"identifier": identifier},
            ip_address=client_ip,
        )
        db.commit()
        raise AppError("INVALID_CREDENTIALS", "Usuario o contraseña incorrectos.", 401)

    if not user.is_active:
        raise AppError("USER_INACTIVE", "La cuenta de usuario está desactivada.", 403)

    login_limiter.reset(rate_key)
    user.last_login_at = utc_now()
    access_token, exp = create_access_token(user.id, user.role.code)
    refresh_token, _, _ = create_refresh_token(user.id, user.role.code)
    db.commit()
    db.refresh(user)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=exp,
        user=build_user_profile(user),
    )


def refresh_session(db: Session, refresh_token: str) -> TokenResponse:
    payload = decode_token(refresh_token, expected_type="refresh")
    user_id = int(payload["sub"])
    jti = str(payload.get("jti", ""))

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise AppError("UNAUTHORIZED", "Usuario no encontrado o inactivo.", 401)

    revoked = list(user.revoked_jtis or [])
    if jti in revoked:
        raise AppError("TOKEN_REVOKED", "El token de refresco ya fue revocado.", 401)

    # Rotar refresh token y revocar el usado (mantiene lista acotada a los últimos 50 JTIs)
    revoked.append(jti)
    user.revoked_jtis = revoked[-50:]

    new_access, exp = create_access_token(user.id, user.role.code)
    new_refresh, _, _ = create_refresh_token(user.id, user.role.code)
    db.commit()

    return TokenResponse(
        access_token=new_access,
        refresh_token=new_refresh,
        expires_at=exp,
        user=build_user_profile(user),
    )


def logout_session(db: Session, user: User, refresh_token: str | None) -> None:
    if refresh_token:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            jti = str(payload.get("jti", ""))
            if jti:
                revoked = list(user.revoked_jtis or [])
                if jti not in revoked:
                    revoked.append(jti)
                    user.revoked_jtis = revoked[-50:]
                    db.commit()
        except AppError:
            pass
