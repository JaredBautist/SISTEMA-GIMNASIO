"""Router HTTP de autenticación (/api/v1/auth)."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.models import User
from app.db.session import get_db
from app.modules.auth.deps import get_current_user
from app.modules.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
    UserProfileOut,
)
from app.modules.auth.service import (
    authenticate_user,
    build_user_profile,
    logout_session,
    refresh_session,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> TokenResponse:
    client_ip = request.client.host if request.client else None
    return authenticate_user(db, payload.username, payload.password, client_ip)


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return refresh_session(db, payload.refresh_token)


@router.post("/logout")
def logout(
    payload: LogoutRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    logout_session(db, current_user, payload.refresh_token if payload else None)
    return {"message": "Sesión cerrada correctamente."}


@router.get("/me", response_model=UserProfileOut)
def me(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    return build_user_profile(current_user)
