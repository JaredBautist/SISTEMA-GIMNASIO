"""Dashboard administrativo (/api/v1/dashboard) y Reportes exportables JSON/CSV/PDF (/api/v1/reports)."""

import csv
from datetime import date
from decimal import Decimal
import io
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from fpdf import FPDF
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.timezone import date_range_bounds_utc, day_bounds_utc, today_in_tz
from app.db.models import (
    AttendanceRecord,
    Customer,
    FinancialCategory,
    FinancialTransaction,
    Membership,
    Payment,
    User,
)
from app.db.session import get_db
from app.modules.auth.deps import require_permission, user_permission_codes
from app.modules.memberships.service import (
    evaluate_membership_status,
    get_current_or_latest_membership,
)
from app.modules.settings.router import get_or_create_gym_settings

dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboard"])
reports_router = APIRouter(prefix="/reports", tags=["Reports"])


@dashboard_router.get("/summary")
def get_dashboard_summary(
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(require_permission("dashboard:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)

    period_start = from_date or today.replace(day=1)
    period_end = to_date or today
    if period_end < period_start:
        raise AppError("INVALID_DATE_RANGE", "to_date debe ser mayor o igual a from_date.", 422)

    day_start_utc, day_end_utc = day_bounds_utc(today, cfg.timezone)
    p_start_utc, p_end_utc = date_range_bounds_utc(period_start, period_end, cfg.timezone)

    all_customers = db.scalars(select(Customer)).all()
    total_customers = len(all_customers)

    active_memberships = 0
    expiring_soon_memberships = 0
    expired_memberships = 0

    for cust in all_customers:
        if cust.status != "ACTIVE":
            continue
        mem = get_current_or_latest_membership(db, cust.id, today)
        if not mem:
            continue
        eff_status, _ = evaluate_membership_status(mem, today, cfg.expiring_soon_days)
        if eff_status == "ACTIVE":
            active_memberships += 1
        elif eff_status == "EXPIRING_SOON":
            active_memberships += 1
            expiring_soon_memberships += 1
        elif eff_status == "EXPIRED":
            expired_memberships += 1

    today_income = db.scalar(
        select(func.coalesce(func.sum(FinancialTransaction.amount), 0)).where(
            FinancialTransaction.type == "INCOME",
            FinancialTransaction.status == "ACTIVE",
            FinancialTransaction.transaction_at >= day_start_utc,
            FinancialTransaction.transaction_at < day_end_utc,
        )
    ) or Decimal("0.00")

    today_checkins = (
        db.scalar(
            select(func.count(AttendanceRecord.id)).where(
                AttendanceRecord.attendance_date == today
            )
        )
        or 0
    )

    period_checkins = (
        db.scalar(
            select(func.count(AttendanceRecord.id)).where(
                AttendanceRecord.attendance_date >= period_start,
                AttendanceRecord.attendance_date <= period_end,
            )
        )
        or 0
    )

    recent_payments_rows = db.execute(
        select(Payment, Customer)
        .join(Customer, Customer.id == Payment.customer_id)
        .where(Payment.status == "COMPLETED")
        .order_by(Payment.paid_at.desc(), Payment.id.desc())
        .limit(10)
    ).all()

    recent_attendance_rows = db.execute(
        select(AttendanceRecord, Customer)
        .join(Customer, Customer.id == AttendanceRecord.customer_id)
        .order_by(AttendanceRecord.check_in_at.desc(), AttendanceRecord.id.desc())
        .limit(10)
    ).all()

    # Solo roles con finance:read ven egresos y balance neto (10-security-specification.md)
    can_view_finance = "finance:read" in user_permission_codes(current_user)
    period_income: Decimal | None = None
    period_expenses: Decimal | None = None
    net_balance: Decimal | None = None

    if can_view_finance:
        period_income = db.scalar(
            select(func.coalesce(func.sum(FinancialTransaction.amount), 0)).where(
                FinancialTransaction.type == "INCOME",
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.transaction_at >= p_start_utc,
                FinancialTransaction.transaction_at < p_end_utc,
            )
        ) or Decimal("0.00")
        period_expenses = db.scalar(
            select(func.coalesce(func.sum(FinancialTransaction.amount), 0)).where(
                FinancialTransaction.type == "EXPENSE",
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.transaction_at >= p_start_utc,
                FinancialTransaction.transaction_at < p_end_utc,
            )
        ) or Decimal("0.00")
        net_balance = period_income - period_expenses

    return {
        "reference_date": today,
        "timezone": cfg.timezone,
        "period": {"from_date": period_start, "to_date": period_end},
        "kpis": {
            "total_customers": total_customers,
            "active_memberships": active_memberships,
            "expiring_soon_memberships": expiring_soon_memberships,
            "expired_memberships": expired_memberships,
            "today_income": today_income,
            "today_checkins": today_checkins,
            "period_checkins": period_checkins,
            "period_income": period_income,
            "period_expenses": period_expenses,
            "net_balance": net_balance,
        },
        "recent_payments": [
            {
                "id": p.id,
                "customer_id": c.id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "concept": p.concept,
                "amount": p.amount,
                "payment_method": p.payment_method,
                "paid_at": p.paid_at,
                "receipt_number": p.receipt.receipt_number if p.receipt else None,
            }
            for p, c in recent_payments_rows
        ],
        "recent_attendance": [
            {
                "id": a.id,
                "customer_id": c.id,
                "customer_name": f"{c.first_name} {c.last_name}",
                "check_in_at": a.check_in_at,
                "check_out_at": a.check_out_at,
                "is_exception": a.is_exception,
            }
            for a, c in recent_attendance_rows
        ],
    }


def _export_csv(headers: list[str], rows: list[list[Any]], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if val is None else str(val) for val in row])
    content = "\ufeff" + buf.getvalue()  # UTF-8 BOM amigable con Excel/LibreOffice
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}.csv"'},
    )


def _export_pdf(title: str, headers: list[str], rows: list[list[Any]], filename: str) -> Response:
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=12)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    safe_title = title.encode("latin-1", "replace").decode("latin-1")
    pdf.cell(0, 10, safe_title, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    col_w = max(20.0, 270.0 / max(1, len(headers)))
    pdf.set_font("Helvetica", "B", 9)
    for h in headers:
        sh = h.encode("latin-1", "replace").decode("latin-1")[:24]
        pdf.cell(col_w, 7, sh, border=1)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    for row in rows:
        for val in row:
            sv = ("" if val is None else str(val)).encode("latin-1", "replace").decode("latin-1")[:26]
            pdf.cell(col_w, 6, sv, border=1)
        pdf.ln()

    pdf_bytes = bytes(pdf.output())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}.pdf"'},
    )


@reports_router.get("/{report_type}")
def generate_report(
    report_type: Literal[
        "customers", "memberships", "payments", "attendance", "visit-frequency", "finance"
    ],
    output_format: Literal["json", "csv", "pdf"] = Query(default="json", alias="format"),
    status_filter: str | None = Query(default=None, alias="status"),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    current_user: User = Depends(require_permission("reports:read")),
    db: Session = Depends(get_db),
) -> Any:
    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)
    start_d = from_date or today.replace(day=1)
    end_d = to_date or today

    if report_type == "finance" and "finance:read" not in user_permission_codes(current_user):
        raise AppError("FORBIDDEN", "No tiene permisos para consultar reportes financieros.", 403)

    title = f"Reporte {report_type}"
    headers: list[str] = []
    table_rows: list[list[Any]] = []
    json_items: list[dict[str, Any]] = []

    if report_type == "customers":
        title = "Reporte de Clientes"
        headers = ["Codigo", "Nombre", "Documento", "Telefono", "Estado", "Fecha Registro"]
        stmt = select(Customer).order_by(Customer.id.asc())
        if status_filter:
            stmt = stmt.where(Customer.status == status_filter)
        for c in db.scalars(stmt).all():
            item = {
                "internal_code": c.internal_code,
                "full_name": f"{c.first_name} {c.last_name}",
                "document_number": c.document_number,
                "phone": c.phone,
                "status": c.status,
                "created_at": c.created_at.strftime("%Y-%m-%d"),
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    elif report_type == "memberships":
        title = "Reporte de Membresias y Vencimientos"
        headers = ["Cliente", "Documento", "Plan", "Inicio", "Vencimiento", "Estado", "Dias Restantes"]
        for m, c in db.execute(
            select(Membership, Customer)
            .join(Customer, Customer.id == Membership.customer_id)
            .order_by(Membership.end_date.asc())
        ).all():
            eff, rem = evaluate_membership_status(m, today, cfg.expiring_soon_days)
            if status_filter and eff != status_filter:
                continue
            item = {
                "customer_name": f"{c.first_name} {c.last_name}",
                "document_number": c.document_number,
                "plan": m.plan_name_snapshot,
                "start_date": str(m.start_date),
                "end_date": str(m.end_date),
                "effective_status": eff,
                "remaining_days": rem,
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    elif report_type == "payments":
        title = f"Reporte de Pagos ({start_d} a {end_d})"
        headers = ["Comprobante", "Fecha", "Cliente", "Concepto", "Valor", "Metodo", "Estado"]
        s_utc, e_utc = date_range_bounds_utc(start_d, end_d, cfg.timezone)
        stmt = (
            select(Payment, Customer)
            .join(Customer, Customer.id == Payment.customer_id)
            .where(Payment.paid_at >= s_utc, Payment.paid_at < e_utc)
            .order_by(Payment.paid_at.desc())
        )
        if status_filter:
            stmt = stmt.where(Payment.status == status_filter)
        for p, c in db.execute(stmt).all():
            item = {
                "receipt_number": p.receipt.receipt_number if p.receipt else "",
                "paid_at": p.paid_at.strftime("%Y-%m-%d %H:%M"),
                "customer_name": f"{c.first_name} {c.last_name}",
                "concept": p.concept,
                "amount": str(p.amount),
                "payment_method": p.payment_method,
                "status": p.status,
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    elif report_type == "attendance":
        title = f"Historial de Asistencia ({start_d} a {end_d})"
        headers = ["Fecha", "Cliente", "Documento", "Entrada", "Salida", "Excepcion", "Motivo"]
        for a, c in db.execute(
            select(AttendanceRecord, Customer)
            .join(Customer, Customer.id == AttendanceRecord.customer_id)
            .where(
                AttendanceRecord.attendance_date >= start_d,
                AttendanceRecord.attendance_date <= end_d,
            )
            .order_by(AttendanceRecord.check_in_at.desc())
        ).all():
            item = {
                "attendance_date": str(a.attendance_date),
                "customer_name": f"{c.first_name} {c.last_name}",
                "document_number": c.document_number,
                "check_in_at": a.check_in_at.strftime("%Y-%m-%d %H:%M"),
                "check_out_at": a.check_out_at.strftime("%Y-%m-%d %H:%M") if a.check_out_at else "",
                "is_exception": "SI" if a.is_exception else "NO",
                "override_reason": a.override_reason or "",
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    elif report_type == "visit-frequency":
        title = f"Frecuencia de Visitas ({start_d} a {end_d})"
        headers = ["Cliente", "Documento", "Total Visitas"]
        rows = db.execute(
            select(
                Customer.first_name,
                Customer.last_name,
                Customer.document_number,
                func.count(AttendanceRecord.id).label("visits"),
            )
            .join(AttendanceRecord, AttendanceRecord.customer_id == Customer.id)
            .where(
                AttendanceRecord.attendance_date >= start_d,
                AttendanceRecord.attendance_date <= end_d,
            )
            .group_by(Customer.id)
            .order_by(func.count(AttendanceRecord.id).desc())
        ).all()
        for fn, ln, doc, visits in rows:
            item = {
                "customer_name": f"{fn} {ln}",
                "document_number": doc,
                "visits": visits,
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    elif report_type == "finance":
        title = f"Movimientos Financieros y Balance ({start_d} a {end_d})"
        headers = ["Fecha", "Tipo", "Categoria", "Concepto", "Metodo", "Valor", "Cierre"]
        s_utc, e_utc = date_range_bounds_utc(start_d, end_d, cfg.timezone)
        for tx, cat in db.execute(
            select(FinancialTransaction, FinancialCategory)
            .join(FinancialCategory, FinancialCategory.id == FinancialTransaction.category_id)
            .where(
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.transaction_at >= s_utc,
                FinancialTransaction.transaction_at < e_utc,
            )
            .order_by(FinancialTransaction.transaction_at.desc())
        ).all():
            item = {
                "transaction_at": tx.transaction_at.strftime("%Y-%m-%d %H:%M"),
                "type": tx.type,
                "category": cat.name,
                "concept": tx.concept,
                "payment_method": tx.payment_method,
                "amount": str(tx.amount),
                "cash_closing_id": tx.cash_closing_id,
            }
            json_items.append(item)
            table_rows.append(list(item.values()))

    if output_format == "csv":
        return _export_csv(headers, table_rows, f"report_{report_type}_{start_d}_{end_d}")
    if output_format == "pdf":
        return _export_pdf(title, headers, table_rows, f"report_{report_type}_{start_d}_{end_d}")

    return {
        "report_type": report_type,
        "title": title,
        "from_date": start_d,
        "to_date": end_d,
        "count": len(json_items),
        "items": json_items,
    }
