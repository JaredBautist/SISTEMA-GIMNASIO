"""Módulo de configuración central del gimnasio (/api/v1/settings)."""

from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.config import get_settings
from app.db.models import GymSettings, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission

router = APIRouter(prefix="/settings", tags=["Settings"])


def get_or_create_gym_settings(db: Session) -> GymSettings:
    cfg = db.get(GymSettings, 1)
    if not cfg:
        cfg = GymSettings(
            id=1,
            gym_name="Gimnasio Principal",
            timezone=get_settings().default_timezone,
            expiring_soon_days=5,
            printer_mode="BROWSER_PRINT",
            printer_width_mm=80,
        )
        db.add(cfg)
        db.flush()
    return cfg


class GymSettingsOut(BaseModel):
    gym_name: str
    tax_id: str | None
    phone: str | None
    address: str | None
    timezone: str
    expiring_soon_days: int
    printer_mode: str
    printer_width_mm: int
    printer_host: str | None
    printer_port: int | None
    updated_at: datetime


class GymSettingsUpdate(BaseModel):
    gym_name: str | None = Field(default=None, min_length=2, max_length=150)
    tax_id: str | None = Field(default=None, max_length=50)
    phone: str | None = Field(default=None, max_length=40)
    address: str | None = Field(default=None, max_length=200)
    timezone: str | None = None
    expiring_soon_days: int | None = Field(default=None, ge=0, le=60)
    printer_mode: Literal["BROWSER_PRINT", "ESCPOS_NETWORK", "ESCPOS_USB"] | None = None
    printer_width_mm: Literal[58, 80] | None = None
    printer_host: str | None = Field(default=None, max_length=120)
    printer_port: int | None = Field(default=None, ge=1, le=65535)

    @field_validator("timezone")
    @classmethod
    def validate_tz(cls, v: str | None) -> str | None:
        if v is not None:
            try:
                ZoneInfo(v)
            except ZoneInfoNotFoundError as exc:
                raise ValueError(f"Zona horaria inválida: {v}") from exc
        return v


@router.get("", response_model=GymSettingsOut)
def read_settings(
    _: User = Depends(require_permission("settings:read")),
    db: Session = Depends(get_db),
) -> GymSettings:
    cfg = get_or_create_gym_settings(db)
    db.commit()
    return cfg


@router.patch("", response_model=GymSettingsOut)
def update_settings(
    payload: GymSettingsUpdate,
    current_user: User = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
) -> GymSettings:
    cfg = get_or_create_gym_settings(db)
    updates = payload.model_dump(exclude_unset=True)
    old_values = {k: getattr(cfg, k) for k in updates}

    for k, val in updates.items():
        setattr(cfg, k, val)

    record_audit(
        db,
        user_id=current_user.id,
        action="SETTINGS_UPDATED",
        entity_type="gym_settings",
        entity_id=cfg.id,
        old_values=old_values,
        new_values=updates,
    )
    db.commit()
    db.refresh(cfg)
    return cfg
