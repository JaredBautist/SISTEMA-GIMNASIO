# Design — Sistema Integral de Gestión de Gimnasios

> **Carpeta Kiro SDD:** `.kiro/specs/gym-management-system/`  
> **Detalle completo de tablas y contratos:** [06-architecture.md](../../../specs/06-architecture.md), [07-database-design.md](../../../specs/07-database-design.md), [08-api-specification.md](../../../specs/08-api-specification.md)

---

## 1. Arquitectura y Límites de Módulos
Monolito modular en capas sobre **Python 3.12+ / FastAPI + SQLAlchemy 2.x + PostgreSQL 16** y SPA en **React + TypeScript + Vite + Tailwind CSS**, orquestado con **Docker Compose** (funcional tanto en mini-PC local como en VPS).

```
backend/app/
├── core/               # config, security (JWT/Argon2id), timezone (America/Bogota), errors, db
├── modules/
│   ├── auth/           # login, refresh, logout, RBAC dependencies
│   ├── users/          # CRUD usuarios y roles
│   ├── settings/       # gym_settings (timezone, expiring_soon_days, printer_mode/width)
│   ├── customers/      # CRUD, búsqueda, desactivación lógica, historial
│   ├── memberships/    # plans, memberships, cálculo vigencia/renovación
│   ├── attendance/     # check-in (MANUAL/QR), excepciones, check-out
│   ├── payments/       # pagos idempotentes, anulaciones, comprobantes + printer_adapter
│   ├── routines/       # [Etapa 2] exercises, routines, customer_routines
│   ├── finance/        # [Etapa 2] categories, transactions, cash_closings
│   └── reports/        # dashboard summary + exportación CSV / PDF
```

**Regla de dependencias:** `router.py` (HTTP + Pydantic + `require_permission`) → `service.py` (lógica pura de dominio + transacción SQL) → `models.py` (SQLAlchemy). La lógica de negocio nunca vive en routers ni en componentes React.

---

## 2. Modelo de Datos Resumido
19 tablas normalizadas en PostgreSQL 16:
- **Seguridad/Config:** `roles`, `permissions`, `role_permissions`, `users`, `gym_settings`, `audit_logs` (*append-only*).
- **Core MVP:** `customers` (`document_number UNIQUE`), `membership_plans` (`DAYS`/`MONTHS`), `memberships` (`CHECK end_date >= start_date`), `payments` (`idempotency_key UNIQUE`), `payment_receipts` (`receipt_number UNIQUE`, `JSONB snapshot`), `attendance_records` (índice único parcial `WHERE check_out_at IS NULL`).
- **Etapa 2:** `exercises`, `routines`, `routine_exercises`, `customer_routines` (índice único parcial `WHERE is_active = true`), `financial_categories`, `financial_transactions` (`payment_id UNIQUE`), `cash_closings`.

---

## 3. Secuencia de Operación Crítica (Asignación/Renovación + Pago + Comprobante)
```mermaid
sequenceDiagram
    actor R as Recepcionista
    participant UI as React SPA
    participant API as FastAPI Router
    participant SVC as Membership & Payment Service
    participant DB as PostgreSQL
    participant PRT as ReceiptPrinter Port

    R->>UI: Selecciona cliente, plan (día/semana/mes) y método pago
    UI->>API: POST /api/v1/memberships/assign (con idempotency_key)
    API->>SVC: Valida RBAC + Pydantic
    SVC->>DB: BEGIN TRANSACTION
    SVC->>DB: Verifica idempotency_key y calcula start_date/end_date (RN-MEM-01/03/04)
    SVC->>DB: INSERT memberships + INSERT payments + INSERT payment_receipts + INSERT audit_logs
    SVC->>DB: COMMIT
    SVC-->>API: 201 Created (membresía + pago + receipt)
    API-->>UI: Muestra resumen y botón Imprimir
    R->>UI: Clic en Imprimir
    UI->>PRT: BROWSER_PRINT (58/80mm) o POST /receipts/{id}/print (ESCPOS)
```

---

## 4. Manejo de Fallos e Integridad
- **Envelope de error único:** `{ "error": { "code", "message", "details", "request_id" } }`.
- **Fallo parcial en transacción:** Si falla la generación del comprobante o la vinculación financiera, `ROLLBACK` completo evita membresías sin pago o pagos sin recibo.
- **Fallo de impresora térmica:** El pago ya está confirmado en BD; `print_status` queda en `FAILED` y la UI ofrece impresión vía navegador (`window.print()`) sin pérdida de datos.
- **Concurrencia:** `idempotency_key` en pagos, índice único parcial en asistencias abiertas y `SELECT ... FOR UPDATE` en cierres de caja.

---

## 5. Decisiones de Arquitectura (ADRs)
- **ADR-01 (Monolito modular vs. microservicios):** Elegido monolito modular por atomicidad ACID financiera, bajo costo operativo y escala real (1–5 usuarios concurrentes).
- **ADR-02 (Impresión híbrida):** `BROWSER_PRINT` (`58mm`/`80mm`) por defecto para funcionar tanto en VPS como en local sin depender de marca de impresora; puerto `ReceiptPrinter` listo para `ESCPOS_NETWORK` / `ESCPOS_USB` en instalaciones locales.
- **ADR-03 (Asistencia desacoplada `MANUAL` → `QR`):** `AttendanceService.check_in` recibe `identification_method`, permitiendo sumar QR en el futuro sin reescribir reglas de acceso.
- **ADR-04 (Evaluación dinámica de vencimientos):** `effective_status` y `remaining_days` se calculan en tiempo real contra `today_in_gym_tz()`, evitando depender de cronjobs para bloquear vencidos.
