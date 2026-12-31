"""Lógica de negocio de referencias únicas de pago, validación server-side y conciliación."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import secrets
import threading
import time
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezone import utc_now
from app.db.models import Customer, Membership, MembershipPlan, PaymentAuditLog, PaymentReference, User
from app.modules.memberships.service import create_membership_in_tx
from app.modules.payment_references.provider import BankMovement, PaymentProvider
from app.modules.payments.service import create_payment_in_tx

DEFAULT_TTL_MINUTES = 15


def _as_utc(dt: datetime) -> datetime:
    """Normaliza timestamps naive (p. ej. SQLite en tests) a UTC para comparaciones seguras."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def generate_payment_reference() -> str:
    """Genera una referencia aleatoria no secuencial con 192 bits de entropía (>= 128 bits)."""
    return f"REF-{secrets.token_urlsafe(24)}"


class AttemptLimiter:
    """Límite en memoria de intentos fallidos por socio o IP para mitigar fuerza bruta.

    shortcut: estado local al proceso, migrar a almacén compartido si hay múltiples réplicas.
    """

    def __init__(self, max_attempts: int = 5, window_seconds: int = 600) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._buckets: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str, now_mono: float) -> deque[float]:
        bucket = self._buckets[key]
        cutoff = now_mono - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return bucket

    def is_limited(self, key: str) -> bool:
        with self._lock:
            return len(self._prune(key, time.monotonic())) >= self.max_attempts

    def record_failure(self, key: str) -> int:
        with self._lock:
            now_mono = time.monotonic()
            bucket = self._prune(key, now_mono)
            bucket.append(now_mono)
            return len(bucket)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


attempt_limiter = AttemptLimiter(max_attempts=5, window_seconds=600)


def log_payment_audit(
    db: Session,
    *,
    action: str,
    result: str,
    payment_reference_id: int | None = None,
    payment_reference_code: str | None = None,
    actor_id: int | None = None,
    customer_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    details: dict[str, Any] | None = None,
) -> PaymentAuditLog:
    """Inserta un evento inmutable en payment_audit_log (append-only)."""
    entry = PaymentAuditLog(
        payment_reference_id=payment_reference_id,
        payment_reference_code=payment_reference_code,
        action=action,
        actor_id=actor_id,
        customer_id=customer_id,
        ip_address=ip_address,
        user_agent=(user_agent or "")[:255] or None,
        result=result,
        details=details,
    )
    db.add(entry)
    db.flush()
    return entry


def _add_flag(ref: PaymentReference, flag: str) -> None:
    flags = list(ref.anomaly_flags or [])
    if flag not in flags:
        flags.append(flag)
        ref.anomaly_flags = flags


def _check_rate_limit(
    db: Session,
    *,
    customer_id: int | None,
    ip_address: str | None,
    user_agent: str | None,
    actor_id: int | None,
    ref_code: str | None,
) -> None:
    keys = []
    if customer_id is not None:
        keys.append(f"cust:{customer_id}")
    if ip_address:
        keys.append(f"ip:{ip_address}")

    for key in keys:
        if attempt_limiter.is_limited(key):
            log_payment_audit(
                db,
                action="RATE_LIMITED",
                result="BLOCKED",
                payment_reference_code=ref_code,
                actor_id=actor_id,
                customer_id=customer_id,
                ip_address=ip_address,
                user_agent=user_agent,
                details={"limiter_key": key},
            )
            db.commit()
            raise AppError(
                "TOO_MANY_ATTEMPTS",
                "Demasiados intentos fallidos. La solicitud fue bloqueada temporalmente y auditada.",
                429,
            )


def _record_failure(
    db: Session,
    ref: PaymentReference | None,
    *,
    customer_id: int | None,
    ip_address: str | None,
) -> None:
    count = 0
    if customer_id is not None:
        count = max(count, attempt_limiter.record_failure(f"cust:{customer_id}"))
    if ip_address:
        count = max(count, attempt_limiter.record_failure(f"ip:{ip_address}"))
    if ref is not None and count >= attempt_limiter.max_attempts:
        _add_flag(ref, "EXCESSIVE_FAILED_ATTEMPTS")
        if ref.status == "PENDING":
            ref.status = "MANUAL_REVIEW"


def create_payment_reference(
    db: Session,
    *,
    customer_id: int,
    concept_type: str,
    concept: str,
    expected_amount: Decimal,
    plan_id: int | None,
    expected_recipient_alias: str | None,
    ttl_minutes: int,
    notes: str | None,
    actor: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> PaymentReference:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    if plan_id is not None:
        plan = db.get(MembershipPlan, plan_id)
        if not plan or not plan.is_active:
            raise AppError("PLAN_NOT_FOUND", "Plan de membresía no encontrado o inactivo.", 404)
        # Si es membresía, usar el precio oficial del servidor si coincide o rechazar manipulación
        if Decimal(expected_amount) != Decimal(plan.price):
            raise AppError(
                "AMOUNT_PLAN_MISMATCH",
                "El monto esperado debe coincidir exactamente con el precio del plan en el servidor.",
                422,
            )

    if expected_amount <= 0:
        raise AppError("INVALID_AMOUNT", "El monto esperado debe ser mayor a cero.", 422)

    now = utc_now()
    ref = PaymentReference(
        payment_reference=generate_payment_reference(),
        customer_id=customer.id,
        plan_id=plan_id,
        concept_type=concept_type,
        concept=concept.strip(),
        expected_amount=Decimal(expected_amount).quantize(Decimal("0.01")),
        expected_recipient_alias=expected_recipient_alias.strip() if expected_recipient_alias else None,
        status="PENDING",
        anomaly_flags=[],
        created_by=actor.id,
        created_at=now,
        expires_at=now + timedelta(minutes=ttl_minutes),
        notes=notes,
    )
    db.add(ref)
    db.flush()

    log_payment_audit(
        db,
        action="REFERENCE_CREATED",
        result="OK",
        payment_reference_id=ref.id,
        payment_reference_code=ref.payment_reference,
        actor_id=actor.id,
        customer_id=customer.id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "concept_type": concept_type,
            "expected_amount": f"{ref.expected_amount:.2f}",
            "expires_at": ref.expires_at.isoformat(),
        },
    )
    db.commit()
    db.refresh(ref)
    return ref


def _confirm_reference_paid_in_tx(
    db: Session,
    *,
    ref: PaymentReference,
    movement: BankMovement,
    actor: User,
    audit_action: str,
    ip_address: str | None,
    user_agent: str | None,
) -> PaymentReference:
    """Confirma PENDING → PAID, crea el pago 1:1 y activa membresía SOLO en este punto."""
    # Impedir reusar el mismo movimiento bancario en dos referencias distintas
    used_tx = db.scalar(
        select(PaymentReference).where(
            PaymentReference.provider_tx_id == movement.provider_tx_id,
            PaymentReference.id != ref.id,
        )
    )
    if used_tx:
        _add_flag(ref, "DUPLICATE_REFERENCE")
        ref.status = "MANUAL_REVIEW"
        log_payment_audit(
            db,
            action="DUPLICATE_ATTEMPT",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=ref.customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "provider_tx_id_already_used", "other_reference_id": used_tx.id},
        )
        db.commit()
        raise AppError(
            "DUPLICATE_PROVIDER_TX",
            "Este movimiento bancario ya fue usado para confirmar otra referencia.",
            409,
        )

    now = utc_now()
    # Transición atómica condicional: impide doble confirmación incluso en motores sin FOR UPDATE
    upd = db.execute(
        update(PaymentReference)
        .where(PaymentReference.id == ref.id, PaymentReference.status == "PENDING")
        .values(
            status="PAID",
            provider_tx_id=movement.provider_tx_id,
            validated_by=actor.id,
            confirmed_at=now,
        )
    )
    if upd.rowcount != 1:
        raise AppError(
            "REFERENCE_ALREADY_PAID",
            "Esta referencia ya fue utilizada y confirmada por otra solicitud concurrente.",
            409,
        )

    membership: Membership | None = None
    if ref.plan_id is not None:
        membership = create_membership_in_tx(
            db,
            customer_id=ref.customer_id,
            plan_id=ref.plan_id,
            requested_start_date=None,
            notes=f"Activada por referencia confirmada {ref.payment_reference}",
            actor=actor,
        )

    payment = create_payment_in_tx(
        db,
        customer_id=ref.customer_id,
        membership=membership,
        concept=ref.concept,
        amount=ref.expected_amount,
        payment_method=movement.payment_method if movement.payment_method in ("CASH", "TRANSFER", "OTHER") else "TRANSFER",
        payment_method_detail=f"REF:{ref.payment_reference}",
        idempotency_key=ref.payment_reference,
        notes=f"Conciliado contra tx {movement.provider_tx_id}",
        actor=actor,
    )

    ref.status = "PAID"
    ref.provider_tx_id = movement.provider_tx_id
    ref.payment_id = payment.id
    ref.membership_id = membership.id if membership else None
    ref.validated_by = actor.id
    ref.confirmed_at = now
    db.flush()

    log_payment_audit(
        db,
        action=audit_action,
        result="PAID",
        payment_reference_id=ref.id,
        payment_reference_code=ref.payment_reference,
        actor_id=actor.id,
        customer_id=ref.customer_id,
        ip_address=ip_address,
        user_agent=user_agent,
        details={
            "provider_tx_id": movement.provider_tx_id,
            "payment_id": payment.id,
            "membership_id": membership.id if membership else None,
            "confirmed_amount": f"{movement.amount:.2f}",
        },
    )
    return ref


def validate_payment_reference(
    db: Session,
    *,
    payment_reference: str,
    customer_id: int,
    claimed_amount: Decimal | None,
    claimed_recipient_alias: str | None,
    provider: PaymentProvider,
    actor: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> PaymentReference:
    """Valida un comprobante exclusivamente del lado del servidor y contra PaymentProvider."""
    ref_code = payment_reference.strip()
    _check_rate_limit(
        db,
        customer_id=customer_id,
        ip_address=ip_address,
        user_agent=user_agent,
        actor_id=actor.id,
        ref_code=ref_code,
    )

    # Bloqueo transaccional para evitar condiciones de carrera / doble confirmación
    ref = db.scalar(
        select(PaymentReference)
        .where(PaymentReference.payment_reference == ref_code)
        .with_for_update()
    )
    if not ref:
        _record_failure(db, None, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="VALIDATION_REJECTED",
            result="REJECTED",
            payment_reference_code=ref_code,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "reference_not_found"},
        )
        db.commit()
        raise AppError("REFERENCE_NOT_FOUND", "Referencia de pago no encontrada.", 404)

    # 1. Validar vinculación estricta al socio
    if ref.customer_id != customer_id:
        _add_flag(ref, "WRONG_CUSTOMER")
        _add_flag(ref, "DUPLICATE_REFERENCE")
        ref.status = "MANUAL_REVIEW" if ref.status == "PENDING" else ref.status
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "wrong_customer", "expected_customer_id": ref.customer_id},
        )
        db.commit()
        raise AppError(
            "REFERENCE_CUSTOMER_MISMATCH",
            "La referencia pertenece a otro socio. Caso marcado para revisión manual.",
            409,
        )

    # 2. Uso único: cualquier intento sobre PAID se rechaza y se audita como posible clonación
    if ref.status == "PAID":
        _add_flag(ref, "DUPLICATE_REFERENCE")
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="DUPLICATE_ATTEMPT",
            result="REJECTED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "already_paid", "confirmed_at": ref.confirmed_at.isoformat() if ref.confirmed_at else None},
        )
        db.commit()
        raise AppError(
            "REFERENCE_ALREADY_PAID",
            "Esta referencia ya fue utilizada y confirmada anteriormente.",
            409,
        )

    # 3. Verificar que siga en estado PENDING
    if ref.status != "PENDING":
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="VALIDATION_REJECTED",
            result=ref.status,
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": f"invalid_status_{ref.status}"},
        )
        db.commit()
        raise AppError(
            "REFERENCE_NOT_PENDING",
            f"La referencia no puede validarse porque está en estado {ref.status}.",
            422,
        )

    # 4. Verificar expiración
    now = utc_now()
    if now > _as_utc(ref.expires_at):
        ref.status = "EXPIRED"
        _add_flag(ref, "EXPIRED_RECEIPT")
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="REFERENCE_EXPIRED",
            result="EXPIRED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"expires_at": ref.expires_at.isoformat()},
        )
        db.commit()
        raise AppError(
            "REFERENCE_EXPIRED",
            "La referencia expiró antes de confirmar el pago. Genera una nueva referencia.",
            422,
        )

    # 5. Validar monto/destinatario reportados antes de consultar el banco
    if claimed_amount is not None and Decimal(claimed_amount).quantize(Decimal("0.01")) != Decimal(ref.expected_amount):
        _add_flag(ref, "AMOUNT_MISMATCH")
        ref.status = "MANUAL_REVIEW"
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "reason": "claimed_amount_mismatch",
                "expected_amount": f"{ref.expected_amount:.2f}",
                "claimed_amount": f"{Decimal(claimed_amount):.2f}",
            },
        )
        db.commit()
        raise AppError(
            "AMOUNT_MISMATCH",
            "El monto informado no coincide exactamente con el esperado. Enviado a revisión manual.",
            422,
        )

    if (
        ref.expected_recipient_alias
        and claimed_recipient_alias
        and claimed_recipient_alias.strip().lower() != ref.expected_recipient_alias.strip().lower()
    ):
        _add_flag(ref, "RECIPIENT_MISMATCH")
        ref.status = "MANUAL_REVIEW"
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "recipient_mismatch"},
        )
        db.commit()
        raise AppError(
            "RECIPIENT_MISMATCH",
            "El destinatario no coincide con el comercio registrado. Enviado a revisión manual.",
            422,
        )

    # 6. Verificación autoritativa contra la fuente de conciliación oficial (PaymentProvider)
    movement = provider.find_movement_by_reference(ref.payment_reference)
    if movement is None:
        _record_failure(db, ref, customer_id=customer_id, ip_address=ip_address)
        log_payment_audit(
            db,
            action="VALIDATION_REJECTED",
            result="REJECTED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "movement_not_found_in_provider"},
        )
        db.commit()
        raise AppError(
            "MOVEMENT_NOT_VERIFIED",
            "El pago aún no aparece confirmado en la cuenta o proveedor oficial.",
            422,
        )

    # 7. Comparar monto, destinatario y ventana temporal del movimiento bancario
    if Decimal(movement.amount).quantize(Decimal("0.01")) != Decimal(ref.expected_amount):
        _add_flag(ref, "AMOUNT_MISMATCH")
        _add_flag(ref, "PROVIDER_MISMATCH")
        ref.status = "MANUAL_REVIEW"
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "reason": "provider_amount_mismatch",
                "expected_amount": f"{ref.expected_amount:.2f}",
                "provider_amount": f"{Decimal(movement.amount):.2f}",
                "provider_tx_id": movement.provider_tx_id,
            },
        )
        db.commit()
        raise AppError(
            "AMOUNT_MISMATCH",
            "El monto del movimiento bancario no coincide con el esperado. Enviado a revisión manual.",
            422,
        )

    if (
        ref.expected_recipient_alias
        and movement.recipient_alias
        and movement.recipient_alias.strip().lower() != ref.expected_recipient_alias.strip().lower()
    ):
        _add_flag(ref, "RECIPIENT_MISMATCH")
        ref.status = "MANUAL_REVIEW"
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "provider_recipient_mismatch", "provider_tx_id": movement.provider_tx_id},
        )
        db.commit()
        raise AppError(
            "RECIPIENT_MISMATCH",
            "El destinatario en el extracto no coincide con el comercio. Enviado a revisión manual.",
            422,
        )

    if _as_utc(movement.occurred_at) > _as_utc(ref.expires_at):
        _add_flag(ref, "EXPIRED_RECEIPT")
        ref.status = "MANUAL_REVIEW"
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "movement_after_expiration", "provider_tx_id": movement.provider_tx_id},
        )
        db.commit()
        raise AppError(
            "REFERENCE_EXPIRED",
            "El movimiento bancario llegó después de la expiración. Enviado a revisión manual.",
            422,
        )

    try:
        _confirm_reference_paid_in_tx(
            db,
            ref=ref,
            movement=movement,
            actor=actor,
            audit_action="RECEIPT_VALIDATED_PAID",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            "CONCURRENT_CONFIRMATION_CONFLICT",
            "Conflicto de concurrencia al confirmar la referencia.",
            409,
        ) from exc

    db.refresh(ref)
    return ref


def confirm_cash_reference(
    db: Session,
    *,
    payment_reference: str,
    customer_id: int,
    received_amount: Decimal,
    actor: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> PaymentReference:
    """Confirma una referencia PENDING pagada en efectivo en recepción (sin extracto bancario)."""
    ref_code = payment_reference.strip()
    ref = db.scalar(
        select(PaymentReference)
        .where(PaymentReference.payment_reference == ref_code)
        .with_for_update()
    )
    if not ref:
        raise AppError("REFERENCE_NOT_FOUND", "Referencia de pago no encontrada.", 404)
    if ref.customer_id != customer_id:
        _add_flag(ref, "WRONG_CUSTOMER")
        ref.status = "MANUAL_REVIEW" if ref.status == "PENDING" else ref.status
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "wrong_customer_cash"},
        )
        db.commit()
        raise AppError("REFERENCE_CUSTOMER_MISMATCH", "La referencia pertenece a otro socio.", 409)
    if ref.status == "PAID":
        _add_flag(ref, "DUPLICATE_REFERENCE")
        log_payment_audit(
            db,
            action="DUPLICATE_ATTEMPT",
            result="REJECTED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"reason": "already_paid_cash"},
        )
        db.commit()
        raise AppError("REFERENCE_ALREADY_PAID", "Esta referencia ya fue confirmada.", 409)
    if ref.status != "PENDING":
        raise AppError(
            "REFERENCE_NOT_PENDING",
            f"La referencia está en estado {ref.status} y no puede confirmarse.",
            422,
        )
    if utc_now() > _as_utc(ref.expires_at):
        ref.status = "EXPIRED"
        _add_flag(ref, "EXPIRED_RECEIPT")
        log_payment_audit(
            db,
            action="REFERENCE_EXPIRED",
            result="EXPIRED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"channel": "CASH"},
        )
        db.commit()
        raise AppError("REFERENCE_EXPIRED", "La referencia expiró. Genera una nueva.", 422)
    if Decimal(received_amount).quantize(Decimal("0.01")) != Decimal(ref.expected_amount):
        _add_flag(ref, "AMOUNT_MISMATCH")
        ref.status = "MANUAL_REVIEW"
        log_payment_audit(
            db,
            action="ANOMALY_FLAGGED",
            result="MANUAL_REVIEW",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=customer_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details={
                "channel": "CASH",
                "expected_amount": f"{ref.expected_amount:.2f}",
                "received_amount": f"{Decimal(received_amount):.2f}",
            },
        )
        db.commit()
        raise AppError("AMOUNT_MISMATCH", "El efectivo recibido no coincide con el monto exacto.", 422)

    mv = BankMovement(
        provider_tx_id=f"CASH-{ref.payment_reference}",
        reference=ref.payment_reference,
        amount=Decimal(ref.expected_amount),
        occurred_at=utc_now(),
        recipient_alias=ref.expected_recipient_alias,
        payment_method="CASH",
    )
    _confirm_reference_paid_in_tx(
        db,
        ref=ref,
        movement=mv,
        actor=actor,
        audit_action="CASH_CONFIRMED_PAID",
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()
    db.refresh(ref)
    return ref


def reconcile_movements(
    db: Session,
    *,
    movements: list[BankMovement],
    actor: User,
) -> dict[str, Any]:
    """Cruza movimientos bancarios con referencias PENDING; huérfanos van a revisión manual."""
    now = utc_now()
    summary = {
        "paid": 0,
        "expired": 0,
        "manual_review": 0,
        "unmatched": 0,
        "duplicates_ignored": 0,
    }

    # 1. Expirar referencias PENDING vencidas
    stale_pending = list(
        db.scalars(
            select(PaymentReference)
            .where(PaymentReference.status == "PENDING", PaymentReference.expires_at < now)
            .with_for_update()
        ).all()
    )
    for ref in stale_pending:
        ref.status = "EXPIRED"
        log_payment_audit(
            db,
            action="REFERENCE_EXPIRED",
            result="EXPIRED",
            payment_reference_id=ref.id,
            payment_reference_code=ref.payment_reference,
            actor_id=actor.id,
            customer_id=ref.customer_id,
            details={"source": "scheduled_reconciliation"},
        )
        summary["expired"] += 1

    # 2. Cruzar movimientos confirmados
    for mv in movements:
        if not mv.reference:
            log_payment_audit(
                db,
                action="UNMATCHED_MOVEMENT",
                result="MANUAL_REVIEW",
                actor_id=actor.id,
                details={
                    "provider_tx_id": mv.provider_tx_id,
                    "amount": f"{Decimal(mv.amount):.2f}",
                    "occurred_at": mv.occurred_at.isoformat(),
                    "reason": "missing_reference",
                },
            )
            summary["unmatched"] += 1
            continue

        ref = db.scalar(
            select(PaymentReference)
            .where(PaymentReference.payment_reference == mv.reference.strip())
            .with_for_update()
        )
        if not ref:
            log_payment_audit(
                db,
                action="UNMATCHED_MOVEMENT",
                result="MANUAL_REVIEW",
                payment_reference_code=mv.reference.strip(),
                actor_id=actor.id,
                details={
                    "provider_tx_id": mv.provider_tx_id,
                    "amount": f"{Decimal(mv.amount):.2f}",
                    "reason": "reference_not_found",
                },
            )
            summary["unmatched"] += 1
            continue

        if ref.status == "PAID":
            summary["duplicates_ignored"] += 1
            log_payment_audit(
                db,
                action="DUPLICATE_ATTEMPT",
                result="REJECTED",
                payment_reference_id=ref.id,
                payment_reference_code=ref.payment_reference,
                actor_id=actor.id,
                customer_id=ref.customer_id,
                details={"source": "scheduled_reconciliation", "provider_tx_id": mv.provider_tx_id},
            )
            continue

        if Decimal(mv.amount).quantize(Decimal("0.01")) != Decimal(ref.expected_amount):
            _add_flag(ref, "AMOUNT_MISMATCH")
            ref.status = "MANUAL_REVIEW"
            log_payment_audit(
                db,
                action="ANOMALY_FLAGGED",
                result="MANUAL_REVIEW",
                payment_reference_id=ref.id,
                payment_reference_code=ref.payment_reference,
                actor_id=actor.id,
                customer_id=ref.customer_id,
                details={
                    "source": "scheduled_reconciliation",
                    "provider_tx_id": mv.provider_tx_id,
                    "expected_amount": f"{ref.expected_amount:.2f}",
                    "provider_amount": f"{Decimal(mv.amount):.2f}",
                },
            )
            summary["manual_review"] += 1
            continue

        if ref.status == "EXPIRED" or _as_utc(mv.occurred_at) > _as_utc(ref.expires_at):
            _add_flag(ref, "EXPIRED_RECEIPT")
            ref.status = "MANUAL_REVIEW"
            log_payment_audit(
                db,
                action="ANOMALY_FLAGGED",
                result="MANUAL_REVIEW",
                payment_reference_id=ref.id,
                payment_reference_code=ref.payment_reference,
                actor_id=actor.id,
                customer_id=ref.customer_id,
                details={
                    "source": "scheduled_reconciliation",
                    "provider_tx_id": mv.provider_tx_id,
                    "reason": "late_movement",
                },
            )
            summary["manual_review"] += 1
            continue

        _confirm_reference_paid_in_tx(
            db,
            ref=ref,
            movement=mv,
            actor=actor,
            audit_action="RECONCILED_PAID",
            ip_address=None,
            user_agent="reconciler",
        )
        summary["paid"] += 1

    db.commit()
    return summary
