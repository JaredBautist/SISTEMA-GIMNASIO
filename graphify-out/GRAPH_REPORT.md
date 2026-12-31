# Graph Report - SISTEMA-GIMNASIO  (2026-12-30)

## Corpus Check
- 94 files · ~57,588 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 900 nodes · 2853 edges · 38 communities (29 shown, 9 thin omitted)
- Extraction: 90% EXTRACTED · 10% INFERRED · 0% AMBIGUOUS · INFERRED: 272 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `257cd688`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- sqlalchemy
- payments/router.py
- auth/service.py
- finance/router.py
- routines/router.py
- package.json
- error_response
- models.py
- environment
- BankMovement
- User
- payment_references/service.py
- compilerOptions
- 00 — Visión General del Proyecto (00-project-overview.md)
- 🏋️‍♂️ SISTEMA-GIMNASIO
- today_in_tz
- 02 — Requisitos Funcionales EARS (02-functional-requirements.md)
- create_app
- 08 - Especificación de API REST (/api/v1)
- ADR-02: Puerto abstracto de impresión térmica (ReceiptPrinter)
- Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)
- 14 - Alcance del MVP y División por Etapas
- backup_db.sh
- errorMsg
- gym-management-backend
- payments/service.py
- attendance/router.py
- test_payment_references.py
- reconcile_endpoint
- AttemptLimiter
- 04 — Casos de Uso Detallados (04-use-cases.md)
- models.py
- client
- Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16)

## God Nodes (most connected - your core abstractions)
1. `User` - 97 edges
2. `AppError` - 68 edges
3. `errorMsg()` - 49 edges
4. `apiFetch()` - 44 edges
5. `Customer` - 42 edges
6. `record_audit()` - 35 edges
7. `get_or_create_gym_settings()` - 34 edges
8. `utc_now()` - 33 edges
9. `Membership` - 31 edges
10. `today_in_tz()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto` --conceptually_related_to--> `Role`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `Customer` --implements--> `REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica`  [INFERRED]
  backend/app/db/models.py → .kiro/requirements.md
- `BR-08: Cumplimiento Ley 1581 de 2012 (Habeas Data, consentimiento y minimización)` --rationale_for--> `Customer`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `User` --implements--> `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings`  [INFERRED]
  backend/app/db/models.py → specs/gym-management-system/specs/02-functional-requirements.md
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

## Communities (38 total, 9 thin omitted)

### Community 1 - "payments/router.py"
Cohesion: 0.08
Nodes (26): Payment, build_escpos_bytes(), dispatch_print(), format_html_ticket(), format_text_ticket(), PrintResult, get_receipt(), get_receipt_html() (+18 more)

### Community 2 - "auth/service.py"
Cohesion: 0.08
Nodes (23): get_settings(), Settings, create_access_token(), create_refresh_token(), create_token(), decode_token(), verify_password(), get_current_user() (+15 more)

### Community 3 - "finance/router.py"
Cohesion: 0.12
Nodes (15): PaginatedResponse, CashClosingCreate, CategoryCreate, CategoryOut, confirm_cash_closing(), create_category(), create_transaction(), list_cash_closings() (+7 more)

### Community 4 - "routines/router.py"
Cohesion: 0.06
Nodes (65): AppError, Customer, CustomerRoutine, Exercise, Membership, Routine, RoutineExercise, User (+57 more)

### Community 5 - "package.json"
Cohesion: 0.09
Nodes (29): dependencies, lucide-react@^0.468.0, react@^18.3.1, react-dom@^18.3.1, react-router-dom@^7.1.1, devDependencies, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+21 more)

### Community 6 - "error_response"
Cohesion: 0.24
Nodes (7): error_response(), get_request_id(), register_exception_handlers(), handle_app_error(), handle_http_exception(), handle_unexpected_error(), handle_validation_error()

### Community 7 - "models.py"
Cohesion: 0.12
Nodes (18): AttendanceRecord, AuditLog, CashClosing, FinancialCategory, GymSettings, MembershipPlan, PaymentAuditLog, Permission (+10 more)

### Community 8 - "environment"
Cohesion: 0.05
Nodes (40): build, depends_on, environment, healthcheck, ports, restart, context, dockerfile (+32 more)

### Community 9 - "BankMovement"
Cohesion: 0.14
Nodes (6): BankMovement, get_payment_provider(), InMemoryStatementProvider, PaymentProvider, test_double_confirmation_simultaneous_only_one_succeeds(), _worker()

### Community 10 - "User"
Cohesion: 0.18
Nodes (11): record_audit(), hash_password(), create_user(), list_roles(), list_users(), RoleOut, _to_user_out(), update_user() (+3 more)

### Community 11 - "payment_references/service.py"
Cohesion: 0.23
Nodes (10): PaymentReference, _add_flag(), _as_utc(), _check_rate_limit(), confirm_cash_reference(), _confirm_reference_paid_in_tx(), log_payment_audit(), reconcile_movements() (+2 more)

### Community 12 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+8 more)

### Community 13 - "00 — Visión General del Proyecto (00-project-overview.md)"
Cohesion: 0.15
Nodes (13): 00 — Visión General del Proyecto (00-project-overview.md), 06 - Arquitectura del Sistema, 09 - Especificación de UI/UX, Barra de Acción Rápida en Recepción (Ctrl+K, check-in en <= 3 pasos), 10 - Especificación de Seguridad e Integridad, 11 - Requisitos No Funcionales, NFR-PERF-01..03: Latencia búsqueda <=300ms, mutaciones <=500ms, dashboard <=1.0s, NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm (+5 more)

### Community 14 - "🏋️‍♂️ SISTEMA-GIMNASIO"
Cohesion: 0.07
Nodes (33): Catálogo de Endpoints REST /api/v1 y permisos RBAC por operación, Arquitectura Técnica y Referencia de API del Backend (ARCHITECTURE_AND_API.md), Respaldo automático pg_dump comprimido (permisos 600, retención 30 días), Backend README — Módulos implementados, operación con uv/Docker, tests y backups, docker-compose.yml — Orquestación de contenedores local y VPS, Servicio Docker backend: FastAPI puerto 8000 con healthcheck /health y bootstrap admin, Servicio Docker db: postgres:16-alpine en loopback 127.0.0.1:5439 (TZ America/Bogota), Tasks SDD — Estado de implementación verificado (.kiro/specs/gym-management-system/tasks.md) (+25 more)

### Community 15 - "today_in_tz"
Cohesion: 0.06
Nodes (29): add_months(), calculate_end_date(), date_range_bounds_utc(), day_bounds_utc(), get_zone(), today_in_tz(), get_balance(), evaluate_membership_status() (+21 more)

### Community 16 - "02 — Requisitos Funcionales EARS (02-functional-requirements.md)"
Cohesion: 0.18
Nodes (11): 02 — Requisitos Funcionales EARS (02-functional-requirements.md), FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR, FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial, FR-DASH-01..04: Dashboard operativo y financiero con filtro de fechas, FR-FIN-01..04 y FR-CSH-01..03: Movimientos financieros vinculados y cierres de caja, FR-MEM-01..07: Planes, cálculo de vigencias, estados ACTIVE/EXPIRING_SOON/EXPIRED y renovaciones, FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm, FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings (+3 more)

### Community 17 - "create_app"
Cohesion: 0.18
Nodes (3): create_app(), Pipeline HTTP: X-Request-ID Middleware → RBAC Router → Servicio Transaccional → Error Envelope, Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)

### Community 18 - "08 - Especificación de API REST (/api/v1)"
Cohesion: 0.33
Nodes (6): 08 - Especificación de API REST (/api/v1), 12 - Estrategia de Pruebas, EDGE-01: Renovación antes del vencimiento (inicia end_date + 1), 16 - Criterios de Aceptación y Matriz de Trazabilidad, Criterios Globales de Aceptación (100% FR, EDGE-01..10, RBAC backend, <=3 pasos), Matriz de Trazabilidad Completa (Requisitos -> Historias -> BD -> API -> Pruebas)

### Community 20 - "Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)"
Cohesion: 0.17
Nodes (8): Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md), REQ-01: Autenticación JWT/Argon2id y autorización RBAC por rol, REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica, REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada, REQ-06: Dashboard operativo y reportes exportables a CSV, REQ-07: Rutinas con historial, contabilidad vinculada 1:1 y cierres de caja FOR UPDATE, Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto, 01 — Requisitos de Negocio (01-business-requirements.md)

### Community 21 - "14 - Alcance del MVP y División por Etapas"
Cohesion: 0.33
Nodes (6): 14 - Alcance del MVP y División por Etapas, Etapa 1: MVP (Autenticación, Clientes, Membresías, Asistencia Manual, Pagos, Impresión, Dashboard), Etapa 2: Gestión deportiva (Rutinas) y financiera (Contabilidad, Cierres de caja, PDF), Fase 1: Seguridad, Clientes y Membresías (Core MVP), Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP), Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)

### Community 23 - "errorMsg"
Cohesion: 0.07
Nodes (109): App(), HomeRedirect(), Protected(), Layout(), NAV_ITEMS, QuickCustomer, ReceiptData, ReceiptModal() (+101 more)

### Community 26 - "payments/service.py"
Cohesion: 0.21
Nodes (12): FinancialTransaction, PaymentReceipt, create_payment_in_tx(), _get_or_create_customer_payments_category(), void_payment_in_tx(), 2. Flujo de validación, REQ-05: Pagos idempotentes, comprobantes térmicos REC-XXXXXX y anulación auditable, Tabla payment_receipts (consecutivo REC y snapshot JSONB) (+4 more)

### Community 27 - "attendance/router.py"
Cohesion: 0.17
Nodes (11): AttendanceOut, check_in(), check_out(), CheckInRequest, list_attendance(), _serialize_attendance(), Endpoints /api/v1/attendance (check-in, check-out), Pantalla de Control de Asistencia (/attendance) (+3 more)

### Community 28 - "test_payment_references.py"
Cohesion: 0.28
Nodes (11): utc_now(), create_payment_reference(), generate_payment_reference(), _setup_entities(), test_amount_mismatch_flags_manual_review(), test_cash_confirmation_marks_paid_and_blocks_reuse(), test_expired_reference_rejected(), test_reconciliation_handles_paid_expired_and_unmatched() (+3 more)

### Community 29 - "reconcile_endpoint"
Cohesion: 0.18
Nodes (13): _client_meta(), confirm_cash_endpoint(), ConfirmCashRequest, create_reference_endpoint(), get_reference_status(), list_payment_audit_log(), PaymentReferenceCreate, PaymentReferenceOut (+5 more)

### Community 30 - "AttemptLimiter"
Cohesion: 0.20
Nodes (4): AttemptLimiter, 1. Amenazas mitigadas, 3. Privacidad y proveedores, Seguridad de Pagos y Vinculación de Referencias

### Community 31 - "04 — Casos de Uso Detallados (04-use-cases.md)"
Cohesion: 0.29
Nodes (7): 04 — Casos de Uso Detallados (04-use-cases.md), UC-01: Alta rápida de cliente + primera membresía + pago + comprobante en transacción única, UC-02: Control de acceso en recepción (Check-in, Check-out y Excepción Manual), UC-03: Renovación de membresía anticipada vs. vencida sin sobrescribir historial, UC-04: Anulación auditable de un pago fuera de cierre de caja, UC-05: Cierre de caja administrativo con bloqueo SELECT FOR UPDATE, UC-06: Asignación de rutina de entrenamiento preservando historial

### Community 32 - "models.py"
Cohesion: 0.16
Nodes (3): get_db(), require_permission(), list_categories()

### Community 37 - "Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16)"
Cohesion: 0.33
Nodes (5): Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16), 07 - Diseño de Base de Datos (PostgreSQL 16 3FN), NFR-AVAIL-01, NFR-SCALE-01, NFR-REC-01: Operación continua, 5k clientes y backups RPO <=24h, Migraciones Alembic y backups diarios pg_dump con retención 30 días, Topología Docker Compose (db PostgreSQL 16 + backend FastAPI + frontend Nginx)

## Knowledge Gaps
- **39 isolated node(s):** `gym-management-backend`, `Fase 3 (T-014..T-016): Rutinas, Finanzas 1:1, Cierres de Caja FOR UPDATE y exportación PDF`, `Tablas roles, permissions y role_permissions`, `NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm`, `Fase 0: Fundación Técnica y Base de Datos` (+34 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 268 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `routines/router.py` to `models.py`, `payments/router.py`, `auth/service.py`, `finance/router.py`, `models.py`, `User`, `payment_references/service.py`, `today_in_tz`, `02 — Requisitos Funcionales EARS (02-functional-requirements.md)`, `payments/service.py`, `attendance/router.py`, `test_payment_references.py`, `reconcile_endpoint`?**
  _High betweenness centrality (0.109) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `User` (e.g. with `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings` and `Tabla users`) actually correct?**
  _`User` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `gym-management-backend`, `Fase 3 (T-014..T-016): Rutinas, Finanzas 1:1, Cierres de Caja FOR UPDATE y exportación PDF`, `Tablas roles, permissions y role_permissions` to the rest of the system?**
  _39 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `payments/router.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07910014513788098 - nodes in this community are weakly interconnected._
- **Why does `AppError` connect `routines/router.py` to `models.py`, `main.py`, `auth/service.py`, `finance/router.py`, `payments/router.py`, `error_response`, `User`, `payment_references/service.py`, `today_in_tz`, `payments/service.py`, `attendance/router.py`, `test_payment_references.py`, `reconcile_endpoint`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `AppError` (e.g. with `LoginRateLimiter` and `logout_session()`) actually correct?**
  _`AppError` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `auth/service.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08013468013468013 - nodes in this community are weakly interconnected._