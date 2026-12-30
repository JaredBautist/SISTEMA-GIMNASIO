"""Pruebas unitarias de fechas, zona horaria America/Bogota (EDGE-10) e impresión térmica (EDGE-09)."""

from datetime import UTC, date, datetime
from decimal import Decimal

from app.core.timezone import add_months, calculate_end_date, today_in_tz
from app.db.models import GymSettings, Membership
from app.modules.memberships.service import evaluate_membership_status
from app.modules.payments.printer import (
    DISCLAIMER_TEXT,
    build_escpos_bytes,
    dispatch_print,
    format_html_ticket,
    format_text_ticket,
)


def test_rn_mem_01_daily_weekly_and_monthly_calculations() -> None:
    # Pase diario (1 día): vence el mismo día
    assert calculate_end_date(date(2026, 4, 10), "DAYS", 1) == date(2026, 4, 10)
    # Semana (7 días): lunes 6 a domingo 12 (7 días calendario inclusive)
    assert calculate_end_date(date(2026, 4, 6), "DAYS", 7) == date(2026, 4, 12)
    # Mes calendario y ajuste de fin de mes (31 enero -> 28 febrero no bisiesto, 29 en bisiesto)
    assert calculate_end_date(date(2026, 1, 31), "MONTHS", 1) == date(2026, 2, 28)
    assert add_months(date(2024, 1, 31), 1) == date(2024, 2, 29)


def test_edge_10_bogota_timezone_midnight_boundary() -> None:
    # 2026-04-10 23:30 en Colombia = 2026-04-11 04:30 UTC
    instant_utc = datetime(2026, 4, 11, 4, 30, 0, tzinfo=UTC)
    bogota_today = today_in_tz("America/Bogota", now=instant_utc)
    assert bogota_today == date(2026, 4, 10)

    mem = Membership(
        customer_id=1,
        plan_id=1,
        plan_name_snapshot="Pase Diario",
        price_snapshot=Decimal("10000.00"),
        start_date=date(2026, 4, 10),
        end_date=date(2026, 4, 10),
        status="ACTIVE",
        created_by=1,
    )
    eff_status, rem = evaluate_membership_status(mem, bogota_today, expiring_soon_days=5)
    # Sigue vigente hoy (EXPIRING_SOON con 0 días restantes hoy), nunca EXPIRED antes de medianoche local
    assert eff_status == "EXPIRING_SOON"
    assert rem == 0

    # 31 minutos después (00:01 local del 11 de abril) -> pasa obligatoriamente a EXPIRED
    after_midnight_utc = datetime(2026, 4, 11, 5, 1, 0, tzinfo=UTC)
    next_day = today_in_tz("America/Bogota", now=after_midnight_utc)
    eff_after, rem_after = evaluate_membership_status(mem, next_day, expiring_soon_days=5)
    assert eff_after == "EXPIRED"
    assert rem_after == 0


def test_edge_09_thermal_ticket_widths_and_printer_failure_fallback() -> None:
    snapshot = {
        "gym_name": "Gimnasio Barrio Fuerza",
        "gym_tax_id": "900123456-1",
        "gym_address": "Calle 10 # 20-30",
        "gym_phone": "3001234567",
        "receipt_number": "REC-000001",
        "issued_at_local": "2026-04-10 18:00:00",
        "customer_name": "Carlos Perez",
        "customer_document": "10203040",
        "concept": "Mensualidad",
        "amount": "90000.00",
        "payment_method": "CASH",
        "membership_plan": "Mensualidad",
        "membership_start": "2026-04-10",
        "membership_end": "2026-05-10",
    }

    txt58 = format_text_ticket(snapshot, width_mm=58)
    txt80 = format_text_ticket(snapshot, width_mm=80)
    html58 = format_html_ticket(snapshot, width_mm=58)

    assert "-" * 32 in txt58
    assert "-" * 48 in txt80
    assert DISCLAIMER_TEXT in txt80
    assert "size: 58mm auto" in html58

    raw = build_escpos_bytes(txt58)
    assert raw.startswith(b"\x1b\x40")
    assert raw.endswith(b"\x1d\x56\x01")

    # Simular impresora ESC/POS de red desconectada -> fallback limpio sin excepción
    cfg_unreachable = GymSettings(
        id=1,
        gym_name="Gimnasio",
        timezone="America/Bogota",
        expiring_soon_days=5,
        printer_mode="ESCPOS_NETWORK",
        printer_width_mm=58,
        printer_host="127.0.0.1",
        printer_port=59999,
    )
    res = dispatch_print(snapshot, cfg_unreachable)
    assert res.printed is False
    assert res.error_message is not None
    assert "REC-000001" in res.html_ticket
