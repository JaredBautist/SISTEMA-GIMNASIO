"""Pruebas integrales de API, matriz RBAC, integridad financiera y escenarios límite EDGE-01 a EDGE-09."""

from datetime import date, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timezone import today_in_tz
from app.db.models import AuditLog, Customer, Membership, MembershipPlan


def _auth_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_auth_lifecycle_and_rate_limit(client: TestClient) -> None:
    # Login exitoso + /me + refresh + logout revoca refresh_token
    r_login = client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "Admin1234!"}
    )
    assert r_login.status_code == 200
    data = r_login.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    r_me = client.get("/api/v1/auth/me", headers=headers)
    assert r_me.status_code == 200
    assert r_me.json()["role"] == "ADMIN"

    r_ref = client.post("/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert r_ref.status_code == 200
    new_refresh = r_ref.json()["refresh_token"]

    # Refresh viejo rotado ya no sirve
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": data["refresh_token"]}).status_code
        == 401
    )

    # Logout revoca el nuevo refresh
    r_out = client.post(
        "/api/v1/auth/logout", json={"refresh_token": new_refresh}, headers=headers
    )
    assert r_out.status_code == 200
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh}).status_code == 401
    )

    # Fuerza bruta -> 429 en el 6to intento
    for _ in range(5):
        res = client.post(
            "/api/v1/auth/login", json={"username": "atacante", "password": "wrongpassword"}
        )
        assert res.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login", json={"username": "atacante", "password": "wrongpassword"}
    )
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "TOO_MANY_LOGIN_ATTEMPTS"


def test_rbac_matrix_enforcement(client: TestClient) -> None:
    admin_h = _auth_headers(client, "admin", "Admin1234!")

    # Crear Recepcionista y Entrenador
    for uname, role in [("recepcion1", "RECEPTIONIST"), ("entrenador1", "TRAINER")]:
        r = client.post(
            "/api/v1/users",
            headers=admin_h,
            json={
                "username": uname,
                "email": f"{uname}@gym.local",
                "full_name": uname.title(),
                "password": "Password123!",
                "role_code": role,
            },
        )
        assert r.status_code == 201

    rec_h = _auth_headers(client, "recepcion1", "Password123!")
    trn_h = _auth_headers(client, "entrenador1", "Password123!")

    # Recepcionista puede crear clientes, pero NO gestionar usuarios, planes ni finanzas
    r_cust = client.post(
        "/api/v1/customers",
        headers=rec_h,
        json={
            "first_name": "Ana",
            "last_name": "Gomez",
            "document_number": "1010-2020",
            "phone": "3100001111",
            "data_consent": True,
        },
    )
    assert r_cust.status_code == 201
    cust_id = r_cust.json()["id"]

    assert client.get("/api/v1/users", headers=rec_h).status_code == 403
    assert client.get("/api/v1/finance/balance", headers=rec_h).status_code == 403
    assert client.get(f"/api/v1/customers/{cust_id}/deactivate", headers=rec_h).status_code in (403, 405)
    assert client.post(f"/api/v1/customers/{cust_id}/deactivate", headers=rec_h).status_code == 403

    # Dashboard de Recepcionista oculta egresos y balance neto
    dash_rec = client.get("/api/v1/dashboard/summary", headers=rec_h)
    assert dash_rec.status_code == 200
    assert dash_rec.json()["kpis"]["period_expenses"] is None
    assert dash_rec.json()["kpis"]["net_balance"] is None

    # Entrenador puede crear ejercicios/rutinas y asignarlas, pero NO cobrar ni hacer check-in
    assert (
        client.post(
            "/api/v1/payments",
            headers=trn_h,
            json={
                "customer_id": cust_id,
                "concept": "Intento",
                "amount": "10000",
                "payment_method": "CASH",
                "idempotency_key": "idem-trainer-forbidden",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/attendance/check-in", headers=trn_h, json={"customer_id": cust_id}
        ).status_code
        == 403
    )

    # Entrenador crea ejercicio + dos rutinas y las asigna preservando historial (RN-RUT-01)
    r_ex = client.post(
        "/api/v1/exercises",
        headers=trn_h,
        json={"name": "Sentadilla Libre", "muscle_group": "Pierna"},
    )
    assert r_ex.status_code == 201
    ex_id = r_ex.json()["id"]

    r_rut1 = client.post(
        "/api/v1/routines",
        headers=trn_h,
        json={
            "name": "Adaptación",
            "items": [{"exercise_id": ex_id, "sets": 3, "reps": "12", "rest_seconds": 60}],
        },
    )
    r_rut2 = client.post(
        "/api/v1/routines",
        headers=trn_h,
        json={
            "name": "Fuerza",
            "items": [{"exercise_id": ex_id, "sets": 5, "reps": "5", "rest_seconds": 120}],
        },
    )
    assert r_rut1.status_code == 201 and r_rut2.status_code == 201

    assert (
        client.post(
            f"/api/v1/customers/{cust_id}/routines",
            headers=trn_h,
            json={"routine_id": r_rut1.json()["id"]},
        ).status_code
        == 201
    )
    assert (
        client.post(
            f"/api/v1/customers/{cust_id}/routines",
            headers=trn_h,
            json={"routine_id": r_rut2.json()["id"]},
        ).status_code
        == 201
    )

    hist_ruts = client.get(f"/api/v1/customers/{cust_id}/routines", headers=trn_h).json()
    assert len(hist_ruts) == 2
    assert hist_ruts[0]["is_active"] is True and hist_ruts[0]["routine"]["name"] == "Fuerza"
    assert hist_ruts[1]["is_active"] is False and hist_ruts[1]["routine"]["name"] == "Adaptación"


def test_edge_cases_memberships_attendance_payments_and_cash_closing(
    client: TestClient, db_session: Session
) -> None:
    admin_h = _auth_headers(client, "admin", "Admin1234!")
    today = today_in_tz("America/Bogota")

    # 1. Crear cliente y verificar rechazo de documento duplicado (normalizado)
    c1 = client.post(
        "/api/v1/customers",
        headers=admin_h,
        json={
            "first_name": "Luis",
            "last_name": "Ramirez",
            "document_number": "80.123.456",
            "phone": "3209998877",
            "data_consent": True,
        },
    )
    assert c1.status_code == 201
    cust_id = c1.json()["id"]

    dup = client.post(
        "/api/v1/customers",
        headers=admin_h,
        json={
            "first_name": "Otro",
            "last_name": "Usuario",
            "document_number": "80-123-456",
            "phone": "3000000000",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "DUPLICATE_DOCUMENT"

    # Planes semilla: Pase Diario (1 día), Semana (7 días), Mensualidad (1 mes)
    plans = {p["name"]: p for p in client.get("/api/v1/membership-plans", headers=admin_h).json()}
    week_plan_id = plans["Semana"]["id"]
    day_plan_id = plans["Pase Diario"]["id"]

    # EDGE-04: Cliente sin membresía -> check-in normal bloqueado con 422, excepción permitida y auditada
    blocked_in = client.post(
        "/api/v1/attendance/check-in", headers=admin_h, json={"customer_id": cust_id}
    )
    assert blocked_in.status_code == 422
    assert blocked_in.json()["error"]["code"] == "MEMBERSHIP_NOT_ACTIVE"

    exc_in = client.post(
        "/api/v1/attendance/check-in",
        headers=admin_h,
        json={
            "customer_id": cust_id,
            "is_exception": True,
            "override_reason": "Clase de cortesía autorizada",
        },
    )
    assert exc_in.status_code == 201
    att_id = exc_in.json()["id"]

    # EDGE-05: Segunda entrada sin salida previa -> 409 Conflict
    dup_in = client.post(
        "/api/v1/attendance/check-in",
        headers=admin_h,
        json={
            "customer_id": cust_id,
            "is_exception": True,
            "override_reason": "Intento duplicado",
        },
    )
    assert dup_in.status_code == 409
    assert dup_in.json()["error"]["code"] == "DUPLICATE_OPEN_ATTENDANCE"

    # Registrar salida (check-out)
    out_res = client.post(f"/api/v1/attendance/{att_id}/check-out", headers=admin_h)
    assert out_res.status_code == 200
    assert out_res.json()["status"] == "CLOSED"

    # EDGE-02: Insertar membresía histórica ya vencida hace 10 días y renovar después del vencimiento
    expired_mem = Membership(
        customer_id=cust_id,
        plan_id=day_plan_id,
        plan_name_snapshot="Pase Diario",
        price_snapshot=Decimal("10000.00"),
        start_date=today - timedelta(days=10),
        end_date=today - timedelta(days=10),
        status="ACTIVE",
        created_by=1,
    )
    db_session.add(expired_mem)
    db_session.commit()
    expired_id = expired_mem.id

    # Consultar perfil: la vencida JAMÁS aparece como ACTIVE
    prof = client.get(f"/api/v1/customers/{cust_id}", headers=admin_h).json()
    assert prof["current_membership"]["effective_status"] == "EXPIRED"

    # Renovar después del vencimiento con pago atómico + EDGE-03 idempotencia
    assign_payload = {
        "customer_id": cust_id,
        "plan_id": week_plan_id,
        "payment": {
            "payment_method": "CASH",
            "idempotency_key": "idem-week-renewal-001",
        },
    }
    ren1 = client.post("/api/v1/memberships/assign", headers=admin_h, json=assign_payload)
    assert ren1.status_code == 201
    mem1 = ren1.json()["membership"]
    pay1_id = ren1.json()["payment_id"]
    assert mem1["start_date"] == str(today)
    assert mem1["end_date"] == str(today + timedelta(days=6))
    assert mem1["previous_membership_id"] == expired_id

    # EDGE-03: Reintento idempotente no duplica membresía ni pago
    ren_retry = client.post("/api/v1/memberships/assign", headers=admin_h, json=assign_payload)
    assert ren_retry.status_code == 201
    assert ren_retry.json()["payment_id"] == pay1_id
    assert ren_retry.json()["membership"]["id"] == mem1["id"]

    # EDGE-01: Renovación anticipada mientras la semana está vigente -> inicia end_date + 1 día
    early_ren = client.post(
        "/api/v1/memberships/assign",
        headers=admin_h,
        json={
            "customer_id": cust_id,
            "plan_id": day_plan_id,
            "payment": {
                "payment_method": "TRANSFER",
                "idempotency_key": "idem-early-renewal-002",
            },
        },
    )
    assert early_ren.status_code == 201
    mem2 = early_ren.json()["membership"]
    pay2_id = early_ren.json()["payment_id"]
    expected_early_start = today + timedelta(days=7)
    assert mem2["start_date"] == str(expected_early_start)
    assert mem2["end_date"] == str(expected_early_start)  # 1 día inclusivo
    # La membresía vigente anterior sigue intacta
    db_session.expire_all()
    unchanged_prev = db_session.get(Membership, mem1["id"])
    assert unchanged_prev is not None and unchanged_prev.end_date == today + timedelta(days=6)

    # Comprobante e impresión navegador (FR-PRT-01/02)
    prt = client.post(f"/api/v1/receipts/{pay1_id}/print", headers=admin_h)
    assert prt.status_code == 200
    assert prt.json()["printed"] is True
    assert prt.json()["receipt_number"] == "REC-000001"

    # EDGE-07: Anular el segundo pago (fuera de cierre) -> pasa a VOIDED y cancela mem2
    void_res = client.post(
        f"/api/v1/payments/{pay2_id}/void",
        headers=admin_h,
        json={"void_reason": "Cliente solicitó cambio de plan"},
    )
    assert void_res.status_code == 200
    assert void_res.json()["status"] == "VOIDED"
    db_session.expire_all()
    cancelled_mem2 = db_session.get(Membership, mem2["id"])
    assert cancelled_mem2 is not None and cancelled_mem2.status == "CANCELLED"

    # Registrar un egreso administrativo (Arriendo $15.000 en efectivo)
    cats = {c["name"]: c["id"] for c in client.get("/api/v1/finance/categories", headers=admin_h).json()}
    exp_res = client.post(
        "/api/v1/finance/transactions",
        headers=admin_h,
        json={
            "type": "EXPENSE",
            "category_id": cats["Arriendo"],
            "concept": "Abono servicios/aseo",
            "amount": "15000.00",
            "payment_method": "CASH",
        },
    )
    assert exp_res.status_code == 201

    # Balance: Ingreso activo = 35000 (Semana, pay2 fue anulado), Egreso = 15000 -> Neto = 20000
    bal = client.get(
        f"/api/v1/finance/balance?from_date={today}&to_date={today}", headers=admin_h
    ).json()
    assert Decimal(str(bal["total_income"])) == Decimal("35000.00")
    assert Decimal(str(bal["total_expenses"])) == Decimal("15000.00")
    assert Decimal(str(bal["net_balance"])) == Decimal("20000.00")

    # EDGE-06: Confirmar cierre de caja -> bloquea transacciones y rechaza segundo cierre igual
    close_res = client.post(
        "/api/v1/cash-closings",
        headers=admin_h,
        json={
            "period_type": "DAILY",
            "from_date": str(today),
            "to_date": str(today),
            "counted_cash": "20000.00",
        },
    )
    assert close_res.status_code == 201
    assert close_res.json()["closed_transaction_count"] == 2
    assert Decimal(str(close_res.json()["cash_difference"])) == Decimal("0.00")

    # Segundo cierre sobre el mismo día sin movimientos nuevos -> 409 NO_OPEN_TRANSACTIONS
    second_close = client.post(
        "/api/v1/cash-closings",
        headers=admin_h,
        json={"period_type": "DAILY", "from_date": str(today), "to_date": str(today)},
    )
    assert second_close.status_code == 409
    assert second_close.json()["error"]["code"] == "NO_OPEN_TRANSACTIONS"

    # EDGE-07 + RN-PAY-02: Intentar anular pay1 ya cerrado en caja -> 422 PAYMENT_IN_CLOSED_CASH
    void_closed = client.post(
        f"/api/v1/payments/{pay1_id}/void",
        headers=admin_h,
        json={"void_reason": "Intento tardío tras cierre"},
    )
    assert void_closed.status_code == 422
    assert void_closed.json()["error"]["code"] == "PAYMENT_IN_CLOSED_CASH"

    # Exportación de reportes CSV y PDF
    csv_rep = client.get("/api/v1/reports/payments?format=csv", headers=admin_h)
    assert csv_rep.status_code == 200
    assert "text/csv" in csv_rep.headers["content-type"]
    assert "REC-000001" in csv_rep.text

    pdf_rep = client.get("/api/v1/reports/finance?format=pdf", headers=admin_h)
    assert pdf_rep.status_code == 200
    assert pdf_rep.headers["content-type"] == "application/pdf"
    assert pdf_rep.content.startswith(b"%PDF-")

    # Verificar bitácora de auditoría poblada
    audits = db_session.scalars(select(AuditLog)).all()
    actions = {a.action for a in audits}
    assert {
        "CUSTOMER_CREATED",
        "ATTENDANCE_OVERRIDE",
        "MEMBERSHIP_ASSIGNED",
        "PAYMENT_REGISTERED",
        "PAYMENT_VOIDED",
        "CASH_CLOSING_CONFIRMED",
    }.issubset(actions)


def test_edge_08_atomic_rollback_prevents_orphan_membership(
    client: TestClient, db_session: Session
) -> None:
    """Si falla la creación del pago dentro de /memberships/assign, no queda membresía huérfana."""
    admin_h = _auth_headers(client, "admin", "Admin1234!")
    c = client.post(
        "/api/v1/customers",
        headers=admin_h,
        json={
            "first_name": "Pedro",
            "last_name": "Rollback",
            "document_number": "99887766",
            "phone": "3001112233",
        },
    ).json()
    plan_id = db_session.scalar(select(MembershipPlan.id).limit(1))

    # Desactivar cliente justo antes o enviar monto inválido (-5) -> falla validación/negocio sin dejar membresía
    bad = client.post(
        "/api/v1/memberships/assign",
        headers=admin_h,
        json={
            "customer_id": c["id"],
            "plan_id": plan_id,
            "payment": {
                "payment_method": "CASH",
                "amount": "-500.00",
                "idempotency_key": "idem-bad-amount-001",
            },
        },
    )
    assert bad.status_code == 422
    orphan = db_session.scalar(select(Membership).where(Membership.customer_id == c["id"]))
    assert orphan is None

    # Desactivar cliente con historial previo conserva cliente en BD como INACTIVE (RN-CLI-02)
    deact = client.post(f"/api/v1/customers/{c['id']}/deactivate", headers=admin_h)
    assert deact.status_code == 200
    assert deact.json()["status"] == "INACTIVE"
    stored = db_session.get(Customer, c["id"])
    assert stored is not None and stored.status == "INACTIVE"


def test_full_crud_settings_search_history_and_operational_reports(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"
    admin_h = _auth_headers(client, "admin", "Admin1234!")

    # Settings GET & PATCH
    assert client.get("/api/v1/settings", headers=admin_h).status_code == 200
    patched_cfg = client.patch(
        "/api/v1/settings",
        headers=admin_h,
        json={"gym_name": "Gimnasio Titan", "printer_width_mm": 58, "expiring_soon_days": 4},
    )
    assert patched_cfg.status_code == 200
    assert patched_cfg.json()["printer_width_mm"] == 58

    # Roles & Users list + PATCH
    assert len(client.get("/api/v1/users/roles", headers=admin_h).json()) == 3
    u_created = client.post(
        "/api/v1/users",
        headers=admin_h,
        json={
            "username": "auxiliar",
            "email": "aux@gym.local",
            "full_name": "Auxiliar",
            "password": "Password123!",
            "role_code": "RECEPTIONIST",
        },
    ).json()
    assert client.get("/api/v1/users", headers=admin_h).status_code == 200
    assert (
        client.patch(
            f"/api/v1/users/{u_created['id']}",
            headers=admin_h,
            json={"full_name": "Auxiliar Recepcion", "role_code": "TRAINER"},
        ).status_code
        == 200
    )

    # Plans POST & PATCH
    p_new = client.post(
        "/api/v1/membership-plans",
        headers=admin_h,
        json={
            "name": "Trimestre",
            "duration_unit": "MONTHS",
            "duration_value": 3,
            "price": "240000.00",
        },
    )
    assert p_new.status_code == 201
    p_id = p_new.json()["id"]
    assert (
        client.patch(
            f"/api/v1/membership-plans/{p_id}",
            headers=admin_h,
            json={"price": "250000.00"},
        ).status_code
        == 200
    )

    # Customers CRUD, search, reactivate, history
    cust = client.post(
        "/api/v1/customers",
        headers=admin_h,
        json={
            "first_name": "Maria",
            "last_name": "Castillo",
            "document_number": "52111222",
            "phone": "3154445566",
            "email": "maria@correo.com",
        },
    ).json()
    cid = cust["id"]
    assert (
        client.patch(
            f"/api/v1/customers/{cid}",
            headers=admin_h,
            json={"phone": "3159990000", "data_consent": True},
        ).status_code
        == 200
    )
    search_res = client.get("/api/v1/customers?q=Castillo&status=ACTIVE", headers=admin_h).json()
    assert search_res["total"] == 1
    client.post(f"/api/v1/customers/{cid}/deactivate", headers=admin_h)
    assert client.post(f"/api/v1/customers/{cid}/reactivate", headers=admin_h).json()["status"] == "ACTIVE"

    # Memberships assign (sin pago inline), pago independiente, suspend & cancel
    m_assign = client.post(
        "/api/v1/memberships/assign",
        headers=admin_h,
        json={"customer_id": cid, "plan_id": p_id},
    ).json()
    mid = m_assign["membership"]["id"]

    pay_res = client.post(
        "/api/v1/payments",
        headers={**admin_h, "Idempotency-Key": "header-idem-key-0001"},
        json={
            "customer_id": cid,
            "membership_id": mid,
            "concept": "Pago Trimestre",
            "amount": "250000.00",
            "payment_method": "TRANSFER",
        },
    )
    assert pay_res.status_code == 201
    pay_id = pay_res.json()["id"]
    assert client.get("/api/v1/payments?method=TRANSFER", headers=admin_h).json()["total"] == 1
    assert client.get(f"/api/v1/receipts/{pay_id}", headers=admin_h).status_code == 200
    assert "58mm" in client.get(f"/api/v1/receipts/{pay_id}/html", headers=admin_h).text

    # Check-in válido + listado de asistencias + historial completo del cliente
    chk = client.post("/api/v1/attendance/check-in", headers=admin_h, json={"customer_id": cid})
    assert chk.status_code == 201
    assert client.get("/api/v1/attendance?only_open=true", headers=admin_h).json()["total"] == 1
    hist = client.get(f"/api/v1/customers/{cid}/history", headers=admin_h).json()
    assert len(hist["memberships"]) == 1 and len(hist["payments"]) == 1 and len(hist["attendance"]) == 1

    # Suspender y cancelar membresía + listado filtrado
    assert (
        client.post(
            f"/api/v1/memberships/{mid}/suspend",
            headers=admin_h,
            json={"reason": "Viaje médico temporal"},
        ).status_code
        == 200
    )
    assert client.get("/api/v1/memberships?status=SUSPENDED", headers=admin_h).json()["total"] == 1
    assert (
        client.post(
            f"/api/v1/memberships/{mid}/cancel",
            headers=admin_h,
            json={"reason": "Retiro definitivo"},
        ).status_code
        == 200
    )

    # Dashboard ADMIN + preview cierre + listado transacciones/cierres + reportes JSON
    dash = client.get("/api/v1/dashboard/summary", headers=admin_h)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["net_balance"] is not None

    today_s = dash.json()["reference_date"]
    assert (
        client.get(
            f"/api/v1/cash-closings/preview?from_date={today_s}&to_date={today_s}",
            headers=admin_h,
        ).status_code
        == 200
    )
    assert client.get("/api/v1/finance/transactions?only_open=true", headers=admin_h).status_code == 200
    assert client.get("/api/v1/cash-closings", headers=admin_h).status_code == 200

    for rtype in ("customers", "memberships", "attendance", "visit-frequency"):
        assert client.get(f"/api/v1/reports/{rtype}", headers=admin_h).status_code == 200
