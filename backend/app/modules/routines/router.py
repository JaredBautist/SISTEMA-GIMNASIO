"""Módulo de rutinas y ejercicios: catálogo, plantillas y asignación con historial (Etapa 2 / FR-RUT-01..04)."""

from datetime import date, datetime
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.timezone import today_in_tz
from app.db.models import Customer, CustomerRoutine, Exercise, Routine, RoutineExercise, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission
from app.modules.settings.router import get_or_create_gym_settings

exercises_router = APIRouter(prefix="/exercises", tags=["Exercises"])
routines_router = APIRouter(prefix="/routines", tags=["Routines"])
customer_routines_router = APIRouter(prefix="/customers", tags=["Customer Routines"])


class ExerciseCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    muscle_group: str = Field(..., min_length=2, max_length=80)
    description: str | None = None
    is_active: bool = True


class ExerciseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    muscle_group: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = None
    is_active: bool | None = None


class ExerciseOut(BaseModel):
    id: int
    name: str
    muscle_group: str
    description: str | None
    is_active: bool
    created_at: datetime


class RoutineItemInput(BaseModel):
    exercise_id: int
    sort_order: int = Field(default=1, ge=1)
    sets: int = Field(..., gt=0, le=50)
    reps: str = Field(..., min_length=1, max_length=50)
    rest_seconds: int = Field(default=60, ge=0, le=3600)
    notes: str | None = Field(default=None, max_length=255)


class RoutineCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = None
    goal: str | None = Field(default=None, max_length=120)
    items: list[RoutineItemInput] = Field(default_factory=list)


class RoutineUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = None
    goal: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None
    items: list[RoutineItemInput] | None = None


class AssignRoutineRequest(BaseModel):
    routine_id: int
    assigned_date: date | None = None
    notes: str | None = None


def _serialize_routine(routine: Routine) -> dict:
    return {
        "id": routine.id,
        "name": routine.name,
        "description": routine.description,
        "goal": routine.goal,
        "created_by": routine.created_by,
        "is_active": routine.is_active,
        "created_at": routine.created_at,
        "updated_at": routine.updated_at,
        "items": [
            {
                "id": item.id,
                "exercise_id": item.exercise_id,
                "exercise_name": item.exercise.name if item.exercise else None,
                "muscle_group": item.exercise.muscle_group if item.exercise else None,
                "sort_order": item.sort_order,
                "sets": item.sets,
                "reps": item.reps,
                "rest_seconds": item.rest_seconds,
                "notes": item.notes,
            }
            for item in routine.items
        ],
    }


@exercises_router.get("", response_model=list[ExerciseOut])
def list_exercises(
    muscle_group: str | None = Query(default=None),
    include_inactive: bool = Query(default=False),
    _: User = Depends(require_permission("routines:read")),
    db: Session = Depends(get_db),
) -> list[Exercise]:
    stmt = select(Exercise).order_by(Exercise.muscle_group.asc(), Exercise.name.asc())
    if not include_inactive:
        stmt = stmt.where(Exercise.is_active == True)  # noqa: E712
    if muscle_group:
        stmt = stmt.where(Exercise.muscle_group.ilike(f"%{muscle_group.strip()}%"))
    return list(db.scalars(stmt).all())


@exercises_router.post("", response_model=ExerciseOut, status_code=status.HTTP_201_CREATED)
def create_exercise(
    payload: ExerciseCreate,
    _: User = Depends(require_permission("routines:manage")),
    db: Session = Depends(get_db),
) -> Exercise:
    clean_name = payload.name.strip()
    if db.scalar(select(Exercise).where(Exercise.name.ilike(clean_name))):
        raise AppError("DUPLICATE_EXERCISE", "Ya existe un ejercicio con ese nombre.", 409)

    ex = Exercise(
        name=clean_name,
        muscle_group=payload.muscle_group.strip(),
        description=payload.description,
        is_active=payload.is_active,
    )
    db.add(ex)
    db.commit()
    db.refresh(ex)
    return ex


@exercises_router.patch("/{exercise_id}", response_model=ExerciseOut)
def update_exercise(
    exercise_id: int,
    payload: ExerciseUpdate,
    _: User = Depends(require_permission("routines:manage")),
    db: Session = Depends(get_db),
) -> Exercise:
    ex = db.get(Exercise, exercise_id)
    if not ex:
        raise AppError("EXERCISE_NOT_FOUND", "Ejercicio no encontrado.", 404)

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        clean_name = updates["name"].strip()
        clash = db.scalar(
            select(Exercise).where(Exercise.name.ilike(clean_name), Exercise.id != ex.id)
        )
        if clash:
            raise AppError("DUPLICATE_EXERCISE", "Ya existe otro ejercicio con ese nombre.", 409)
        updates["name"] = clean_name

    for k, val in updates.items():
        setattr(ex, k, val)
    db.commit()
    db.refresh(ex)
    return ex


@routines_router.get("")
def list_routines(
    include_inactive: bool = Query(default=False),
    _: User = Depends(require_permission("routines:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    stmt = select(Routine).order_by(Routine.id.desc())
    if not include_inactive:
        stmt = stmt.where(Routine.is_active == True)  # noqa: E712
    routines = db.scalars(stmt).all()
    return [_serialize_routine(r) for r in routines]


@routines_router.get("/{routine_id}")
def get_routine(
    routine_id: int,
    _: User = Depends(require_permission("routines:read")),
    db: Session = Depends(get_db),
) -> dict:
    routine = db.get(Routine, routine_id)
    if not routine:
        raise AppError("ROUTINE_NOT_FOUND", "Rutina no encontrada.", 404)
    return _serialize_routine(routine)


def _validate_and_build_items(db: Session, items: list[RoutineItemInput]) -> list[RoutineExercise]:
    built: list[RoutineExercise] = []
    for idx, item in enumerate(items, start=1):
        ex = db.get(Exercise, item.exercise_id)
        if not ex or not ex.is_active:
            raise AppError(
                "EXERCISE_NOT_AVAILABLE",
                f"El ejercicio ID {item.exercise_id} no existe o está inactivo.",
                422,
            )
        built.append(
            RoutineExercise(
                exercise_id=ex.id,
                sort_order=item.sort_order or idx,
                sets=item.sets,
                reps=item.reps.strip(),
                rest_seconds=item.rest_seconds,
                notes=item.notes,
            )
        )
    return built


@routines_router.post("", status_code=status.HTTP_201_CREATED)
def create_routine(
    payload: RoutineCreate,
    current_user: User = Depends(require_permission("routines:manage")),
    db: Session = Depends(get_db),
) -> dict:
    routine = Routine(
        name=payload.name.strip(),
        description=payload.description,
        goal=payload.goal,
        created_by=current_user.id,
        is_active=True,
    )
    routine.items = _validate_and_build_items(db, payload.items)
    db.add(routine)
    db.flush()
    record_audit(
        db,
        user_id=current_user.id,
        action="ROUTINE_CREATED",
        entity_type="routines",
        entity_id=routine.id,
        new_values={"name": routine.name, "exercise_count": len(routine.items)},
    )
    db.commit()
    db.refresh(routine)
    return _serialize_routine(routine)


@routines_router.patch("/{routine_id}")
def update_routine(
    routine_id: int,
    payload: RoutineUpdate,
    current_user: User = Depends(require_permission("routines:manage")),
    db: Session = Depends(get_db),
) -> dict:
    routine = db.get(Routine, routine_id)
    if not routine:
        raise AppError("ROUTINE_NOT_FOUND", "Rutina no encontrada.", 404)

    if payload.name is not None:
        routine.name = payload.name.strip()
    if payload.description is not None:
        routine.description = payload.description
    if payload.goal is not None:
        routine.goal = payload.goal
    if payload.is_active is not None:
        routine.is_active = payload.is_active
    if payload.items is not None:
        routine.items.clear()
        db.flush()
        routine.items = _validate_and_build_items(db, payload.items)

    record_audit(
        db,
        user_id=current_user.id,
        action="ROUTINE_UPDATED",
        entity_type="routines",
        entity_id=routine.id,
        new_values={"name": routine.name},
    )
    db.commit()
    db.refresh(routine)
    return _serialize_routine(routine)


@customer_routines_router.get("/{customer_id}/routines")
def list_customer_routines(
    customer_id: int,
    _: User = Depends(require_permission("routines:read")),
    db: Session = Depends(get_db),
) -> list[dict]:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    assignments = db.scalars(
        select(CustomerRoutine)
        .where(CustomerRoutine.customer_id == customer_id)
        .order_by(CustomerRoutine.is_active.desc(), CustomerRoutine.id.desc())
    ).all()
    return [
        {
            "id": a.id,
            "customer_id": a.customer_id,
            "routine_id": a.routine_id,
            "assigned_by": a.assigned_by,
            "assigned_date": a.assigned_date,
            "end_date": a.end_date,
            "is_active": a.is_active,
            "notes": a.notes,
            "routine": _serialize_routine(a.routine) if a.routine else None,
        }
        for a in assignments
    ]


@customer_routines_router.post("/{customer_id}/routines", status_code=status.HTTP_201_CREATED)
def assign_routine_to_customer(
    customer_id: int,
    payload: AssignRoutineRequest,
    current_user: User = Depends(require_permission("routines:assign")),
    db: Session = Depends(get_db),
) -> dict:
    customer = db.get(Customer, customer_id)
    if not customer or customer.status != "ACTIVE":
        raise AppError(
            "CUSTOMER_NOT_AVAILABLE",
            "El cliente no existe o se encuentra inactivo.",
            422,
        )

    routine = db.get(Routine, payload.routine_id)
    if not routine or not routine.is_active:
        raise AppError("ROUTINE_NOT_AVAILABLE", "La rutina no existe o está inactiva.", 404)

    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)
    assigned_date = payload.assigned_date or today

    # RN-RUT-01: Desactivar asignación activa previa sin sobrescribir historial
    prev_active = db.scalars(
        select(CustomerRoutine).where(
            CustomerRoutine.customer_id == customer.id,
            CustomerRoutine.is_active == True,  # noqa: E712
        )
    ).all()
    for prev in prev_active:
        prev.is_active = False
        prev.end_date = assigned_date
    db.flush()

    assignment = CustomerRoutine(
        customer_id=customer.id,
        routine_id=routine.id,
        assigned_by=current_user.id,
        assigned_date=assigned_date,
        is_active=True,
        notes=payload.notes,
    )
    db.add(assignment)
    db.flush()

    record_audit(
        db,
        user_id=current_user.id,
        action="ROUTINE_ASSIGNED",
        entity_type="customer_routines",
        entity_id=assignment.id,
        new_values={"customer_id": customer.id, "routine_id": routine.id},
    )
    db.commit()
    db.refresh(assignment)
    return {
        "id": assignment.id,
        "customer_id": assignment.customer_id,
        "routine_id": assignment.routine_id,
        "assigned_by": assignment.assigned_by,
        "assigned_date": assignment.assigned_date,
        "end_date": assignment.end_date,
        "is_active": assignment.is_active,
        "notes": assignment.notes,
        "routine": _serialize_routine(routine),
    }
