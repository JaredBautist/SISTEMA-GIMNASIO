"""Seed idempotente de roles, matriz RBAC, configuración, planes base y categorías financieras."""

from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models import (
    FinancialCategory,
    GymSettings,
    MembershipPlan,
    Permission,
    Role,
    User,
)
from app.db.session import SessionLocal

PERMISSIONS_CATALOG: list[tuple[str, str, str]] = [
    ("dashboard:read", "dashboard", "Consultar indicadores del dashboard"),
    ("customers:read", "customers", "Consultar clientes e historial"),
    ("customers:create", "customers", "Registrar nuevos clientes"),
    ("customers:update", "customers", "Actualizar datos de clientes"),
    ("customers:deactivate", "customers", "Desactivar o reactivar clientes"),
    ("plans:manage", "memberships", "Crear y editar planes de membresía"),
    ("memberships:read", "memberships", "Consultar membresías y vencimientos"),
    ("memberships:create", "memberships", "Asignar y renovar membresías"),
    ("memberships:manage", "memberships", "Suspender o cancelar membresías"),
    ("attendance:read", "attendance", "Consultar historial de asistencias"),
    ("attendance:create", "attendance", "Registrar entradas y salidas"),
    ("attendance:override", "attendance", "Autorizar excepción manual de ingreso"),
    ("payments:read", "payments", "Consultar pagos y comprobantes"),
    ("payments:create", "payments", "Registrar pagos"),
    ("payments:void", "payments", "Anular pagos registrados"),
    ("receipts:print", "payments", "Imprimir comprobantes de pago"),
    ("routines:read", "routines", "Consultar ejercicios y rutinas"),
    ("routines:manage", "routines", "Crear y editar ejercicios y rutinas"),
    ("routines:assign", "routines", "Asignar rutinas a clientes"),
    ("finance:read", "finance", "Consultar movimientos y balance financiero"),
    ("finance:manage", "finance", "Registrar ingresos adicionales y egresos"),
    ("cash_closings:read", "finance", "Consultar cierres de caja"),
    ("cash_closings:manage", "finance", "Ejecutar y confirmar cierres de caja"),
    ("reports:read", "reports", "Consultar y exportar reportes"),
    ("users:manage", "users", "Administrar usuarios y roles"),
    ("settings:read", "settings", "Consultar configuración del gimnasio"),
    ("settings:manage", "settings", "Modificar configuración del gimnasio"),
]

ROLE_MATRIX: dict[str, tuple[str, str, list[str]]] = {
    "ADMIN": (
        "Administrador",
        "Acceso completo al sistema administrativo, operativo y financiero.",
        [code for code, _, _ in PERMISSIONS_CATALOG],
    ),
    "RECEPTIONIST": (
        "Recepcionista",
        "Operación diaria de recepción: clientes, membresías, cobros, recibos y accesos.",
        [
            "dashboard:read",
            "customers:read",
            "customers:create",
            "customers:update",
            "memberships:read",
            "memberships:create",
            "attendance:read",
            "attendance:create",
            "attendance:override",
            "payments:read",
            "payments:create",
            "receipts:print",
            "reports:read",
            "settings:read",
        ],
    ),
    "TRAINER": (
        "Entrenador",
        "Consulta de clientes activos y gestión/asignación de rutinas de entrenamiento.",
        [
            "customers:read",
            "routines:read",
            "routines:manage",
            "routines:assign",
        ],
    ),
}

DEFAULT_PLANS: list[tuple[str, str, str, int, Decimal]] = [
    ("Pase Diario", "Acceso por el día actual", "DAYS", 1, Decimal("10000.00")),
    ("Semana", "Acceso durante 7 días calendario continuos", "DAYS", 7, Decimal("35000.00")),
    ("Mensualidad", "Acceso durante 1 mes completo", "MONTHS", 1, Decimal("90000.00")),
]

DEFAULT_CATEGORIES: list[tuple[str, str, bool]] = [
    ("Pagos de Clientes", "INCOME", True),
    ("Inscripciones", "INCOME", False),
    ("Productos y Servicios Adicionales", "INCOME", False),
    ("Otros Ingresos", "INCOME", False),
    ("Arriendo", "EXPENSE", False),
    ("Servicios Públicos", "EXPENSE", False),
    ("Mantenimiento", "EXPENSE", False),
    ("Compra de Implementos", "EXPENSE", False),
    ("Nómina", "EXPENSE", False),
    ("Otros Gastos", "EXPENSE", False),
]


def seed_database(db: Session) -> None:
    settings = get_settings()

    # 1. Permisos
    existing_perms = {p.code: p for p in db.scalars(select(Permission)).all()}
    for code, module, desc in PERMISSIONS_CATALOG:
        if code not in existing_perms:
            perm = Permission(code=code, module=module, description=desc)
            db.add(perm)
            existing_perms[code] = perm
    db.flush()

    # 2. Roles y asignación RBAC
    existing_roles = {r.code: r for r in db.scalars(select(Role)).all()}
    for role_code, (role_name, role_desc, perm_codes) in ROLE_MATRIX.items():
        role = existing_roles.get(role_code)
        if not role:
            role = Role(code=role_code, name=role_name, description=role_desc)
            db.add(role)
            existing_roles[role_code] = role
        role.permissions = [existing_perms[c] for c in perm_codes]
    db.flush()

    # 3. Configuración singleton del gimnasio
    gym_cfg = db.get(GymSettings, 1)
    if not gym_cfg:
        db.add(
            GymSettings(
                id=1,
                gym_name="Gimnasio Principal",
                timezone=settings.default_timezone,
                expiring_soon_days=5,
                printer_mode="BROWSER_PRINT",
                printer_width_mm=80,
            )
        )

    # 4. Usuario ADMIN inicial
    admin_user = db.scalar(select(User).where(User.username == settings.initial_admin_username))
    if not admin_user:
        db.add(
            User(
                role_id=existing_roles["ADMIN"].id,
                username=settings.initial_admin_username,
                email=settings.initial_admin_email,
                full_name=settings.initial_admin_full_name,
                password_hash=hash_password(settings.initial_admin_password),
                is_active=True,
                revoked_jtis=[],
            )
        )

    # 5. Planes base (Día, Semana, Mes) si la tabla está vacía
    if not db.scalar(select(MembershipPlan.id).limit(1)):
        for name, desc, unit, val, price in DEFAULT_PLANS:
            db.add(
                MembershipPlan(
                    name=name,
                    description=desc,
                    duration_unit=unit,
                    duration_value=val,
                    price=price,
                    is_active=True,
                )
            )

    # 6. Categorías financieras base
    existing_cats = {c.name for c in db.scalars(select(FinancialCategory)).all()}
    for name, cat_type, is_sys in DEFAULT_CATEGORIES:
        if name not in existing_cats:
            db.add(
                FinancialCategory(
                    name=name,
                    type=cat_type,
                    is_system=is_sys,
                    is_active=True,
                )
            )

    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed_database(session)
        print("Seed completado correctamente.")
