# Graph Report - SISTEMA-GIMNASIO  (2026-12-30)

## Corpus Check
- 93 files · ~56,120 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 884 nodes · 2789 edges · 37 communities (29 shown, 8 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 311 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c026898d`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- main.py
- list_payments
- auth/service.py
- finance/router.py
- routines/router.py
- package.json
- error_response
- today_in_tz
- environment
- payment_references/service.py
- User
- memberships/router.py
- compilerOptions
- 00 — Visión General del Proyecto (00-project-overview.md)
- 🏋️‍♂️ SISTEMA-GIMNASIO
- Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)
- 02 — Requisitos Funcionales EARS (02-functional-requirements.md)
- create_app
- 08 - Especificación de API REST (/api/v1)
- ADR-02: Puerto abstracto de impresión térmica (ReceiptPrinter)
- Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)
- 14 - Alcance del MVP y División por Etapas
- backup_db.sh
- errorMsg
- gym-management-backend
- get_or_create_gym_settings
- attendance/router.py
- test_domain_dates_and_printer.py
- reports/router.py
- Payment
- Membership
- models.py
- calculate_end_date
- GymSettingsUpdate
- client

## God Nodes (most connected - your core abstractions)
1. `User` - 96 edges
2. `AppError` - 72 edges
3. `errorMsg()` - 44 edges
4. `Customer` - 43 edges
5. `apiFetch()` - 42 edges
6. `record_audit()` - 35 edges
7. `Membership` - 34 edges
8. `get_or_create_gym_settings()` - 34 edges
9. `utc_now()` - 32 edges
10. `today_in_tz()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto` --conceptually_related_to--> `Role`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `User` --implements--> `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings`  [INFERRED]
  backend/app/db/models.py → specs/gym-management-system/specs/02-functional-requirements.md
- `Customer` --implements--> `REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica`  [INFERRED]
  backend/app/db/models.py → .kiro/requirements.md
- `BR-08: Cumplimiento Ley 1581 de 2012 (Habeas Data, consentimiento y minimización)` --rationale_for--> `Customer`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `check_in()` --implements--> `REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada`  [INFERRED]
  backend/app/modules/attendance/router.py → .kiro/requirements.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Transacción atómica ACID de asignación/renovación de membresía, cobro idempotente, recibo consecutivo, asiento contable 1:1 y auditoría** — kiro_design_secuencia_asignacion_pago, specs_gym_management_system_specs_04_use_cases_uc_01_onboarding_payment, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_membership, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction, backend_app_core_audit_record_audit [EXTRACTED 1.00]
- **Transacción ACID atómica de membresía, pago, comprobante e ingreso financiero** — specs_gym_management_system_specs_06_architecture_adr_01, specs_gym_management_system_specs_12_testing_strategy_edge_03, specs_gym_management_system_specs_12_testing_strategy_edge_08, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction [EXTRACTED 1.00]
- **Subsistema desacoplado de impresión térmica (ADR-02, BROWSER_PRINT/ESCPOS, RSK-01/02, EDGE-09)** — specs_gym_management_system_specs_06_architecture_adr_02, specs_gym_management_system_specs_09_ui_ux_specification_thermal_receipt_modal, specs_gym_management_system_specs_12_testing_strategy_edge_09, specs_gym_management_system_specs_13_deployment_strategy_printer_deployment_scenarios, specs_gym_management_system_specs_17_risk_analysis_rsk_01_02_printer, backend_app_modules_payments_printer_dispatch_print, backend_app_db_models_gymsettings [EXTRACTED 1.00]
- **Integridad contable entre pagos de clientes, movimientos financieros, anulaciones y cierres de caja con bloqueo FOR UPDATE** — specs_gym_management_system_specs_05_business_rules_rn_pay_01_04, specs_gym_management_system_specs_05_business_rules_rn_fin_01_03, specs_gym_management_system_specs_04_use_cases_uc_04_void_payment, specs_gym_management_system_specs_04_use_cases_uc_05_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_modules_finance_router_confirm_cash_closing, backend_app_db_models_financialtransaction, backend_app_db_models_cashclosing [INFERRED 0.95]
- **Garantía de evaluación exacta de vigencias y bloqueo de vencidos en zona horaria America/Bogota** — specs_gym_management_system_specs_05_business_rules_rn_time_01_02, specs_gym_management_system_specs_05_business_rules_rn_mem_01, specs_gym_management_system_specs_05_business_rules_rn_mem_02, kiro_design_evaluacion_dinamica_vencimientos, backend_app_core_timezone_today_in_tz, backend_app_core_timezone_calculate_end_date, backend_app_modules_memberships_service_evaluate_membership_status, backend_app_modules_attendance_router_check_in [INFERRED 0.95]
- **Integridad y concurrencia de cierres de caja y anulación de pagos (FOR UPDATE, EDGE-06, EDGE-07, RSK-04)** — specs_gym_management_system_specs_10_security_specification_financial_integrity_rules, specs_gym_management_system_specs_12_testing_strategy_edge_06, specs_gym_management_system_specs_12_testing_strategy_edge_07, specs_gym_management_system_specs_17_risk_analysis_rsk_04_concurrency, backend_app_modules_finance_router_confirm_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_db_models_cashclosing, backend_app_core_audit_record_audit [INFERRED 0.95]

## Communities (37 total, 8 thin omitted)

### Community 0 - "main.py"
Cohesion: 0.12
Nodes (5): upgrade(), upgrade(), Permission, seed_database(), get_db()

### Community 1 - "list_payments"
Cohesion: 0.21
Nodes (11): get_receipt(), get_receipt_html(), _get_receipt_or_404(), list_payments(), PaymentCreateRequest, PaymentOut, print_receipt(), register_payment() (+3 more)

### Community 2 - "auth/service.py"
Cohesion: 0.07
Nodes (23): get_settings(), Settings, create_access_token(), create_refresh_token(), create_token(), decode_token(), verify_password(), get_current_user() (+15 more)

### Community 3 - "finance/router.py"
Cohesion: 0.14
Nodes (21): PaginatedResponse, CashClosing, FinancialCategory, FinancialTransaction, CashClosingCreate, CategoryCreate, CategoryOut, confirm_cash_closing() (+13 more)

### Community 4 - "routines/router.py"
Cohesion: 0.10
Nodes (44): AppError, Customer, CustomerRoutine, Exercise, RolePermission, Routine, RoutineExercise, User (+36 more)

### Community 5 - "package.json"
Cohesion: 0.09
Nodes (29): dependencies, lucide-react@^0.468.0, react@^18.3.1, react-dom@^18.3.1, react-router-dom@^7.1.1, devDependencies, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+21 more)

### Community 6 - "error_response"
Cohesion: 0.24
Nodes (7): error_response(), get_request_id(), register_exception_handlers(), handle_app_error(), handle_http_exception(), handle_unexpected_error(), handle_validation_error()

### Community 7 - "today_in_tz"
Cohesion: 0.35
Nodes (4): date_range_bounds_utc(), day_bounds_utc(), get_zone(), today_in_tz()

### Community 8 - "environment"
Cohesion: 0.05
Nodes (40): build, depends_on, environment, healthcheck, ports, restart, context, dockerfile (+32 more)

### Community 9 - "payment_references/service.py"
Cohesion: 0.06
Nodes (41): utc_now(), MembershipPlan, PaymentAuditLog, PaymentReference, BankMovement, get_payment_provider(), InMemoryStatementProvider, PaymentProvider (+33 more)

### Community 10 - "User"
Cohesion: 0.11
Nodes (25): hash_password(), Role, create_user(), list_roles(), list_users(), RoleOut, _to_user_out(), update_user() (+17 more)

### Community 11 - "memberships/router.py"
Cohesion: 0.18
Nodes (17): dependency(), user_permission_codes(), assign_or_renew_membership(), cancel_membership(), _change_membership_status(), create_plan(), InlinePaymentPayload, list_memberships() (+9 more)

### Community 12 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+8 more)

### Community 13 - "00 — Visión General del Proyecto (00-project-overview.md)"
Cohesion: 0.17
Nodes (11): 00 — Visión General del Proyecto (00-project-overview.md), 06 - Arquitectura del Sistema, 09 - Especificación de UI/UX, Barra de Acción Rápida en Recepción (Ctrl+K, check-in en <= 3 pasos), 10 - Especificación de Seguridad e Integridad, NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm, 13 - Estrategia de Despliegue e Infraestructura, 15 - Plan de Implementación (+3 more)

### Community 14 - "🏋️‍♂️ SISTEMA-GIMNASIO"
Cohesion: 0.10
Nodes (21): 🚧 Alcance y Exclusiones Explícitas, 📡 API REST y Documentación, 🏗️ Arquitectura y Stack Tecnológico, ✨ Características Principales, 💾 Copias de Seguridad (Backups), 🔑 Credenciales por Defecto, ✅ Estado del Proyecto, 📂 Estructura del Repositorio (+13 more)

### Community 15 - "Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)"
Cohesion: 0.11
Nodes (8): evaluate_membership_status(), test_edge_10_bogota_timezone_midnight_boundary(), Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md), Secuencia transaccional: Asignación/Renovación + Pago + Comprobante + Auditoría, Fase 1 (T-004..T-008): Auth RBAC, Users/Settings, Customers, Memberships y UI Base, 05 — Reglas de Negocio Deterministas (05-business-rules.md), Semáforo visual de estados de membresía (ACTIVE/EXPIRING_SOON/EXPIRED/SUSPENDED), EDGE-10: Cambio de día en zona horaria America/Bogota

### Community 16 - "02 — Requisitos Funcionales EARS (02-functional-requirements.md)"
Cohesion: 0.20
Nodes (10): 02 — Requisitos Funcionales EARS (02-functional-requirements.md), FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR, FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial, FR-FIN-01..04 y FR-CSH-01..03: Movimientos financieros vinculados y cierres de caja, FR-MEM-01..07: Planes, cálculo de vigencias, estados ACTIVE/EXPIRING_SOON/EXPIRED y renovaciones, FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm, FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings, FR-RUT-01..04: Catálogo de ejercicios, plantillas de rutinas e historial por cliente (+2 more)

### Community 17 - "create_app"
Cohesion: 0.17
Nodes (6): create_app(), Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16), 07 - Diseño de Base de Datos (PostgreSQL 16 3FN), NFR-AVAIL-01, NFR-SCALE-01, NFR-REC-01: Operación continua, 5k clientes y backups RPO <=24h, Migraciones Alembic y backups diarios pg_dump con retención 30 días, Topología Docker Compose (db PostgreSQL 16 + backend FastAPI + frontend Nginx)

### Community 18 - "08 - Especificación de API REST (/api/v1)"
Cohesion: 0.33
Nodes (6): 08 - Especificación de API REST (/api/v1), 12 - Estrategia de Pruebas, EDGE-01: Renovación antes del vencimiento (inicia end_date + 1), 16 - Criterios de Aceptación y Matriz de Trazabilidad, Criterios Globales de Aceptación (100% FR, EDGE-01..10, RBAC backend, <=3 pasos), Matriz de Trazabilidad Completa (Requisitos -> Historias -> BD -> API -> Pruebas)

### Community 20 - "Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)"
Cohesion: 0.15
Nodes (9): Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md), REQ-01: Autenticación JWT/Argon2id y autorización RBAC por rol, REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica, REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada, REQ-05: Pagos idempotentes, comprobantes térmicos REC-XXXXXX y anulación auditable, REQ-06: Dashboard operativo y reportes exportables a CSV, REQ-07: Rutinas con historial, contabilidad vinculada 1:1 y cierres de caja FOR UPDATE, Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto (+1 more)

### Community 21 - "14 - Alcance del MVP y División por Etapas"
Cohesion: 0.33
Nodes (6): 14 - Alcance del MVP y División por Etapas, Etapa 1: MVP (Autenticación, Clientes, Membresías, Asistencia Manual, Pagos, Impresión, Dashboard), Etapa 2: Gestión deportiva (Rutinas) y financiera (Contabilidad, Cierres de caja, PDF), Fase 1: Seguridad, Clientes y Membresías (Core MVP), Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP), Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)

### Community 23 - "errorMsg"
Cohesion: 0.07
Nodes (102): App(), HomeRedirect(), Protected(), Layout(), NAV_ITEMS, QuickCustomer, ReceiptData, ReceiptModal() (+94 more)

### Community 26 - "get_or_create_gym_settings"
Cohesion: 0.14
Nodes (13): record_audit(), GymSettings, create_payment_in_tx(), _get_or_create_customer_payments_category(), void_payment_in_tx(), get_or_create_gym_settings(), read_settings(), update_settings() (+5 more)

### Community 27 - "attendance/router.py"
Cohesion: 0.11
Nodes (14): AttendanceRecord, AttendanceOut, check_in(), check_out(), CheckInRequest, list_attendance(), _serialize_attendance(), test_postgres_concurrent_payments_attendance_and_cash_closing() (+6 more)

### Community 28 - "test_domain_dates_and_printer.py"
Cohesion: 0.22
Nodes (7): build_escpos_bytes(), dispatch_print(), format_html_ticket(), format_text_ticket(), PrintResult, test_edge_09_thermal_ticket_widths_and_printer_failure_fallback(), EDGE-09: Pérdida de conexión de red o fallo de impresora térmica

### Community 29 - "reports/router.py"
Cohesion: 0.17
Nodes (9): _export_csv(), _export_pdf(), generate_report(), get_dashboard_summary(), FR-DASH-01..04: Dashboard operativo y financiero con filtro de fechas, Endpoint GET /api/v1/dashboard/summary, Endpoints /api/v1/reports/{type}, /users y /settings, 11 - Requisitos No Funcionales (+1 more)

### Community 30 - "Payment"
Cohesion: 0.25
Nodes (7): Payment, PaymentReceipt, 2. Flujo de validación, 3. Privacidad y proveedores, Seguridad de Pagos y Vinculación de Referencias, Tabla payment_receipts (consecutivo REC y snapshot JSONB), Tabla payments (idempotency_key único y estado COMPLETED/VOIDED)

### Community 31 - "Membership"
Cohesion: 0.11
Nodes (21): AuditLog, Membership, create_membership_in_tx(), get_current_or_latest_membership(), _auth_headers(), test_auth_lifecycle_and_rate_limit(), test_edge_08_atomic_rollback_prevents_orphan_membership(), test_edge_cases_memberships_attendance_payments_and_cash_closing() (+13 more)

### Community 33 - "calculate_end_date"
Cohesion: 0.29
Nodes (5): add_months(), calculate_end_date(), test_rn_mem_01_daily_weekly_and_monthly_calculations(), REQ-03: Planes DAYS/MONTHS, evaluación EXPIRED en America/Bogota y renovaciones, EDGE-02: Renovación después del vencimiento (inicia today)

## Knowledge Gaps
- **39 isolated node(s):** `gym-management-backend`, `Tabla audit_logs (append-only inmutable)`, `Tablas roles, permissions y role_permissions`, `Tabla payment_receipts (consecutivo REC y snapshot JSONB)`, `EDGE-07: Anulación de un pago y bloqueo por cierre confirmado` (+34 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 260 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `routines/router.py` to `models.py`, `main.py`, `auth/service.py`, `finance/router.py`, `list_payments`, `payment_references/service.py`, `User`, `memberships/router.py`, `02 — Requisitos Funcionales EARS (02-functional-requirements.md)`, `get_or_create_gym_settings`, `attendance/router.py`, `reports/router.py`, `Membership`?**
  _High betweenness centrality (0.108) - this node is a cross-community bridge._
- **Are the 74 inferred relationships involving `User` (e.g. with `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings` and `Tabla users`) actually correct?**
  _`User` has 74 INFERRED edges - model-reasoned connections that need verification._
- **What connects `gym-management-backend`, `Tabla audit_logs (append-only inmutable)`, `Tablas roles, permissions y role_permissions` to the rest of the system?**
  _39 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `main.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12433862433862433 - nodes in this community are weakly interconnected._
- **Why does `AppError` connect `routines/router.py` to `models.py`, `list_payments`, `auth/service.py`, `finance/router.py`, `error_response`, `payment_references/service.py`, `User`, `memberships/router.py`, `get_or_create_gym_settings`, `attendance/router.py`, `reports/router.py`, `Membership`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Are the 7 inferred relationships involving `AppError` (e.g. with `LoginRateLimiter` and `logout_session()`) actually correct?**
  _`AppError` has 7 INFERRED edges - model-reasoned connections that need verification._
- **Should `auth/service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06547619047619048 - nodes in this community are weakly interconnected._