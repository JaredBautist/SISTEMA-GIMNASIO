"""Módulo de administración de usuarios y roles (/api/v1/users)."""

from datetime import datetime
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.security import hash_password
from app.db.models import Role, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission

router = APIRouter(prefix="/users", tags=["Users"])


class RoleOut(BaseModel):
    id: int
    code: str
    name: str
    description: str | None


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=60)
    email: str = Field(..., min_length=5, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=8, max_length=128)
    role_code: str = Field(..., pattern="^(ADMIN|RECEPTIONIST|TRAINER)$")


class UserUpdate(BaseModel):
    email: str | None = Field(default=None, min_length=5, max_length=120)
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    role_code: str | None = Field(default=None, pattern="^(ADMIN|RECEPTIONIST|TRAINER)$")
    is_active: bool | None = None


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: str
    role_name: str
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        role=user.role.code,
        role_name=user.role.name,
        is_active=user.is_active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


@router.get("/roles", response_model=list[RoleOut])
def list_roles(
    _: User = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> list[RoleOut]:
    roles = db.scalars(select(Role).order_by(Role.id)).all()
    return [RoleOut(id=r.id, code=r.code, name=r.name, description=r.description) for r in roles]


@router.get("", response_model=list[UserOut])
def list_users(
    _: User = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> list[UserOut]:
    users = db.scalars(select(User).order_by(User.id)).all()
    return [_to_user_out(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    current_user: User = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> UserOut:
    uname = payload.username.strip().lower()
    email = payload.email.strip().lower()
    existing = db.scalar(
        select(User).where(or_(User.username.ilike(uname), User.email.ilike(email)))
    )
    if existing:
        raise AppError("DUPLICATE_USER", "El nombre de usuario o correo ya está registrado.", 409)

    role = db.scalar(select(Role).where(Role.code == payload.role_code))
    if not role:
        raise AppError("ROLE_NOT_FOUND", "El rol especificado no existe.", 404)

    user = User(
        role_id=role.id,
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        is_active=True,
        revoked_jtis=[],
    )
    db.add(user)
    db.flush()
    record_audit(
        db,
        user_id=current_user.id,
        action="USER_CREATED",
        entity_type="users",
        entity_id=user.id,
        new_values={"username": uname, "role": role.code},
    )
    db.commit()
    db.refresh(user)
    return _to_user_out(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    current_user: User = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.get(User, user_id)
    if not user:
        raise AppError("USER_NOT_FOUND", "Usuario no encontrado.", 404)

    if payload.is_active is False and user.id == current_user.id:
        raise AppError("CANNOT_DEACTIVATE_SELF", "No puede desactivar su propia cuenta.", 422)

    if payload.email is not None:
        email = payload.email.strip().lower()
        clash = db.scalar(select(User).where(User.email.ilike(email), User.id != user.id))
        if clash:
            raise AppError("DUPLICATE_EMAIL", "El correo ya pertenece a otro usuario.", 409)
        user.email = email

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.password is not None:
        user.password_hash = hash_password(payload.password)
    if payload.role_code is not None:
        role = db.scalar(select(Role).where(Role.code == payload.role_code))
        if not role:
            raise AppError("ROLE_NOT_FOUND", "El rol especificado no existe.", 404)
        user.role_id = role.id
    if payload.is_active is not None:
        user.is_active = payload.is_active

    record_audit(
        db,
        user_id=current_user.id,
        action="USER_UPDATED",
        entity_type="users",
        entity_id=user.id,
        new_values=payload.model_dump(exclude_unset=True, exclude={"password"}),
    )
    db.commit()
    db.refresh(user)
    return _to_user_out(user)
