# Graph Report - SISTEMA-GIMNASIO  (2026-12-30)

## Corpus Check
- 86 files · ~50,022 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 772 nodes · 2419 edges · 37 communities (27 shown, 10 thin omitted)
- Extraction: 89% EXTRACTED · 11% INFERRED · 0% AMBIGUOUS · INFERRED: 259 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `76e5d676`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- models.py
- get_or_create_gym_settings
- auth/service.py
- finance/router.py
- routines/router.py
- package.json
- error_response
- today_in_tz
- environment
- AppError
- User
- memberships/router.py
- compilerOptions
- 00 — Visión General del Proyecto (00-project-overview.md)
- Backend README — Módulos implementados, operación con uv/Docker, tests y backups
- Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)
- 02 — Requisitos Funcionales EARS (02-functional-requirements.md)
- main.py
- 00 — Visión General del Proyecto (00-project-overview.md)
- ADR-02: Puerto abstracto de impresión térmica (ReceiptPrinter)
- Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)
- 14 - Alcance del MVP y División por Etapas
- backup_db.sh
- errorMsg
- gym-management-backend
- get_or_create_gym_settings
- attendance/router.py
- auth/router.py
- reports/router.py
- config.py
- test_api_rbac_and_edge_cases.py
- deps.py
- test_postgres_concurrent_payments_attendance_and_cash_closing
- 04 — Casos de Uso Detallados (04-use-cases.md)
- client
- 0001_initial_schema.py

## God Nodes (most connected - your core abstractions)
1. `User` - 82 edges
2. `AppError` - 59 edges
3. `errorMsg()` - 44 edges
4. `apiFetch()` - 42 edges
5. `Customer` - 39 edges
6. `record_audit()` - 35 edges
7. `get_or_create_gym_settings()` - 34 edges
8. `today_in_tz()` - 31 edges
9. `Membership` - 29 edges
10. `ErrorBanner()` - 27 edges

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

## Communities (37 total, 10 thin omitted)

### Community 0 - "models.py"
Cohesion: 0.12
Nodes (10): AuditLog, Permission, Role, RolePermission, seed_database(), Base, get_db(), db_session() (+2 more)

### Community 1 - "get_or_create_gym_settings"
Cohesion: 0.10
Nodes (24): Payment, PaymentReceipt, build_escpos_bytes(), dispatch_print(), format_html_ticket(), format_text_ticket(), PrintResult, get_receipt() (+16 more)

### Community 2 - "auth/service.py"
Cohesion: 0.15
Nodes (9): get_settings(), create_access_token(), create_refresh_token(), create_token(), decode_token(), verify_password(), authenticate_user(), LoginRateLimiter (+1 more)

### Community 3 - "finance/router.py"
Cohesion: 0.12
Nodes (22): PaginatedResponse, date_range_bounds_utc(), CashClosing, FinancialCategory, FinancialTransaction, CashClosingCreate, CategoryCreate, CategoryOut (+14 more)

### Community 4 - "routines/router.py"
Cohesion: 0.15
Nodes (25): CustomerRoutine, Exercise, Routine, RoutineExercise, assign_routine_to_customer(), AssignRoutineRequest, create_exercise(), create_routine() (+17 more)

### Community 5 - "package.json"
Cohesion: 0.09
Nodes (29): dependencies, lucide-react@^0.468.0, react@^18.3.1, react-dom@^18.3.1, react-router-dom@^7.1.1, devDependencies, tailwindcss@^4.0.0, @tailwindcss/vite@^4.0.0 (+21 more)

### Community 6 - "error_response"
Cohesion: 0.18
Nodes (7): error_response(), get_request_id(), register_exception_handlers(), handle_app_error(), handle_http_exception(), handle_unexpected_error(), handle_validation_error()

### Community 7 - "today_in_tz"
Cohesion: 0.11
Nodes (16): add_months(), calculate_end_date(), day_bounds_utc(), get_zone(), today_in_tz(), Membership, create_membership_in_tx(), evaluate_membership_status() (+8 more)

### Community 8 - "environment"
Cohesion: 0.05
Nodes (40): build, depends_on, environment, healthcheck, ports, restart, context, dockerfile (+32 more)

### Community 9 - "AppError"
Cohesion: 0.16
Nodes (17): record_audit(), AppError, Customer, create_customer(), CustomerCreate, CustomerOut, CustomerUpdate, deactivate_customer() (+9 more)

### Community 10 - "User"
Cohesion: 0.25
Nodes (12): hash_password(), User, create_user(), list_roles(), list_users(), RoleOut, _to_user_out(), update_user() (+4 more)

### Community 11 - "memberships/router.py"
Cohesion: 0.19
Nodes (17): MembershipPlan, assign_or_renew_membership(), cancel_membership(), _change_membership_status(), create_plan(), InlinePaymentPayload, list_memberships(), list_plans() (+9 more)

### Community 12 - "compilerOptions"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+8 more)

### Community 13 - "00 — Visión General del Proyecto (00-project-overview.md)"
Cohesion: 0.12
Nodes (13): 06 - Arquitectura del Sistema, Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16), 07 - Diseño de Base de Datos (PostgreSQL 16 3FN), 09 - Especificación de UI/UX, Barra de Acción Rápida en Recepción (Ctrl+K, check-in en <= 3 pasos), 10 - Especificación de Seguridad e Integridad, NFR-AVAIL-01, NFR-SCALE-01, NFR-REC-01: Operación continua, 5k clientes y backups RPO <=24h, NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm (+5 more)

### Community 14 - "Backend README — Módulos implementados, operación con uv/Docker, tests y backups"
Cohesion: 0.18
Nodes (13): Respaldo automático pg_dump comprimido (permisos 600, retención 30 días), Backend README — Módulos implementados, operación con uv/Docker, tests y backups, docker-compose.yml — Orquestación de contenedores local y VPS, Servicio Docker backend: FastAPI puerto 8000 con healthcheck /health y bootstrap admin, Servicio Docker db: postgres:16-alpine en loopback 127.0.0.1:5439 (TZ America/Bogota), Tasks SDD — Estado de implementación verificado (.kiro/specs/gym-management-system/tasks.md), Fase 0 (T-001..T-003): Fundación backend/frontend, Docker Compose, timezone y migración 19 tablas, Fase 2 (T-009..T-013): Payments/Receipts, Attendance, Dashboard/Reports, UI Recepción y Backup pg_dump (+5 more)

### Community 15 - "Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)"
Cohesion: 0.14
Nodes (4): Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md), Secuencia transaccional: Asignación/Renovación + Pago + Comprobante + Auditoría, Fase 1 (T-004..T-008): Auth RBAC, Users/Settings, Customers, Memberships y UI Base, 05 — Reglas de Negocio Deterministas (05-business-rules.md)

### Community 16 - "02 — Requisitos Funcionales EARS (02-functional-requirements.md)"
Cohesion: 0.17
Nodes (12): 02 — Requisitos Funcionales EARS (02-functional-requirements.md), FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR, FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial, FR-DASH-01..04: Dashboard operativo y financiero con filtro de fechas, FR-FIN-01..04 y FR-CSH-01..03: Movimientos financieros vinculados y cierres de caja, FR-MEM-01..07: Planes, cálculo de vigencias, estados ACTIVE/EXPIRING_SOON/EXPIRED y renovaciones, FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm, FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings (+4 more)

### Community 18 - "00 — Visión General del Proyecto (00-project-overview.md)"
Cohesion: 0.20
Nodes (11): 00 — Visión General del Proyecto (00-project-overview.md), 08 - Especificación de API REST (/api/v1), 11 - Requisitos No Funcionales, NFR-PERF-01..03: Latencia búsqueda <=300ms, mutaciones <=500ms, dashboard <=1.0s, 12 - Estrategia de Pruebas, EDGE-01: Renovación antes del vencimiento (inicia end_date + 1), 15 - Plan de Implementación, Fase 0: Fundación Técnica y Base de Datos (+3 more)

### Community 20 - "Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)"
Cohesion: 0.14
Nodes (10): Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md), REQ-01: Autenticación JWT/Argon2id y autorización RBAC por rol, REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica, REQ-03: Planes DAYS/MONTHS, evaluación EXPIRED en America/Bogota y renovaciones, REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada, REQ-05: Pagos idempotentes, comprobantes térmicos REC-XXXXXX y anulación auditable, REQ-06: Dashboard operativo y reportes exportables a CSV, REQ-07: Rutinas con historial, contabilidad vinculada 1:1 y cierres de caja FOR UPDATE (+2 more)

### Community 21 - "14 - Alcance del MVP y División por Etapas"
Cohesion: 0.33
Nodes (6): 14 - Alcance del MVP y División por Etapas, Etapa 1: MVP (Autenticación, Clientes, Membresías, Asistencia Manual, Pagos, Impresión, Dashboard), Etapa 2: Gestión deportiva (Rutinas) y financiera (Contabilidad, Cierres de caja, PDF), Fase 1: Seguridad, Clientes y Membresías (Core MVP), Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP), Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)

### Community 23 - "errorMsg"
Cohesion: 0.07
Nodes (102): App(), HomeRedirect(), Protected(), Layout(), NAV_ITEMS, QuickCustomer, ReceiptData, ReceiptModal() (+94 more)

### Community 26 - "get_or_create_gym_settings"
Cohesion: 0.14
Nodes (12): GymSettings, create_payment_in_tx(), _get_or_create_customer_payments_category(), get_or_create_gym_settings(), GymSettingsOut, GymSettingsUpdate, read_settings(), update_settings() (+4 more)

### Community 27 - "attendance/router.py"
Cohesion: 0.16
Nodes (15): utc_now(), AttendanceRecord, AttendanceOut, check_in(), check_out(), CheckInRequest, list_attendance(), _serialize_attendance() (+7 more)

### Community 28 - "auth/router.py"
Cohesion: 0.20
Nodes (12): login(), logout(), me(), refresh(), LoginRequest, LogoutRequest, RefreshRequest, TokenResponse (+4 more)

### Community 29 - "reports/router.py"
Cohesion: 0.15
Nodes (11): require_permission(), dependency(), _export_csv(), _export_pdf(), generate_report(), get_dashboard_summary(), Catálogo de Endpoints REST /api/v1 y permisos RBAC por operación, Arquitectura Técnica y Referencia de API del Backend (ARCHITECTURE_AND_API.md) (+3 more)

### Community 31 - "test_api_rbac_and_edge_cases.py"
Cohesion: 0.36
Nodes (6): _auth_headers(), test_auth_lifecycle_and_rate_limit(), test_edge_08_atomic_rollback_prevents_orphan_membership(), test_edge_cases_memberships_attendance_payments_and_cash_closing(), test_full_crud_settings_search_history_and_operational_reports(), test_rbac_matrix_enforcement()

### Community 34 - "04 — Casos de Uso Detallados (04-use-cases.md)"
Cohesion: 0.33
Nodes (6): 04 — Casos de Uso Detallados (04-use-cases.md), UC-01: Alta rápida de cliente + primera membresía + pago + comprobante en transacción única, UC-02: Control de acceso en recepción (Check-in, Check-out y Excepción Manual), UC-03: Renovación de membresía anticipada vs. vencida sin sobrescribir historial, UC-04: Anulación auditable de un pago fuera de cierre de caja, UC-05: Cierre de caja administrativo con bloqueo SELECT FOR UPDATE

## Knowledge Gaps
- **39 isolated node(s):** `gym-management-backend`, `Tabla payment_receipts (consecutivo REC y snapshot JSONB)`, `Tabla gym_settings (configuración singleton y zona horaria)`, `EDGE-09: Pérdida de conexión de red o fallo de impresora térmica`, `Tablas roles, permissions y role_permissions` (+34 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 227 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `models.py`, `deps.py`, `auth/service.py`, `finance/router.py`, `get_or_create_gym_settings`, `routines/router.py`, `today_in_tz`, `AppError`, `memberships/router.py`, `02 — Requisitos Funcionales EARS (02-functional-requirements.md)`, `get_or_create_gym_settings`, `attendance/router.py`, `auth/router.py`, `reports/router.py`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Are the 63 inferred relationships involving `User` (e.g. with `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings` and `Tabla users`) actually correct?**
  _`User` has 63 INFERRED edges - model-reasoned connections that need verification._
- **What connects `gym-management-backend`, `Tabla payment_receipts (consecutivo REC y snapshot JSONB)`, `Tabla gym_settings (configuración singleton y zona horaria)` to the rest of the system?**
  _39 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `models.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12299465240641712 - nodes in this community are weakly interconnected._
- **Why does `00 — Visión General del Proyecto (00-project-overview.md)` connect `00 — Visión General del Proyecto (00-project-overview.md)` to `04 — Casos de Uso Detallados (04-use-cases.md)`, `00 — Visión General del Proyecto (00-project-overview.md)`, `Backend README — Módulos implementados, operación con uv/Docker, tests y backups`, `Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md)`, `02 — Requisitos Funcionales EARS (02-functional-requirements.md)`, `ADR-02: Puerto abstracto de impresión térmica (ReceiptPrinter)`, `Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)`, `14 - Alcance del MVP y División por Etapas`?**
  _High betweenness centrality (0.047) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `AppError` (e.g. with `LoginRateLimiter` and `logout_session()`) actually correct?**
  _`AppError` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `get_or_create_gym_settings` be split into smaller, more focused modules?**
  _Cohesion score 0.09830866807610994 - nodes in this community are weakly interconnected._