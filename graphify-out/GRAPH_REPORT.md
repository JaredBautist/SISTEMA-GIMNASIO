# Graph Report - Sistema Gimnasio  (2026-12-31)

## Corpus Check
- 94 files · ~61,939 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 7 file(s) not represented in the graph (top: (none) 2, .example 1, .ini 1)

## Summary
- 899 nodes · 2976 edges · 35 communities (27 shown, 8 thin omitted)
- Extraction: 87% EXTRACTED · 13% INFERRED · 0% AMBIGUOUS · INFERRED: 376 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b5e30be1`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ORM Models, Finance & Audit
- Payment
- JWT Security & Authentication
- generate_report
- memberships/router.py
- Migrations & Gym Settings
- FastAPI Error Envelope & App
- session.py
- Dashboard & CSV/PDF Reports
- Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)
- Users & Roles Management
- User
- Attendance Check-In & Overrides
- Decisiones Confirmadas (impresora general BROWSER_PRINT, local/VPS, override recepcionista, planes día/semana/mes, sin DIAN)
- Docker Ops & SDD Task Plan
- routines/router.py
- EARS Functional Requirements
- Deterministic Business Rules
- Overview & User Stories
- 01 — Requisitos de Negocio (01-business-requirements.md)
- MVP Scope & Stage Division
- PostgreSQL Backup Automation
- Implementation Roadmap Foundation
- Project Metadata
- models.py
- today_in_tz
- AttemptLimiter
- 04 — Casos de Uso Detallados (04-use-cases.md)
- models.py
- 07 - Diseño de Base de Datos (PostgreSQL 16 3FN)
- GymSettingsUpdate
- 09 - Especificación de UI/UX

## God Nodes (most connected - your core abstractions)
1. `User` - 106 edges
2. `AppError` - 79 edges
3. `Customer` - 45 edges
4. `utc_now()` - 40 edges
5. `Membership` - 37 edges
6. `record_audit()` - 35 edges
7. `get_or_create_gym_settings()` - 34 edges
8. `today_in_tz()` - 33 edges
9. `Base` - 32 edges
10. `apiFetch()` - 31 edges

## Surprising Connections (you probably didn't know these)
- `calculate_end_date()` --implements--> `REQ-03: Planes DAYS/MONTHS, evaluación EXPIRED en America/Bogota y renovaciones`  [INFERRED]
  backend/app/core/timezone.py → .kiro/requirements.md
- `Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto` --conceptually_related_to--> `Role`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `User` --implements--> `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings`  [INFERRED]
  backend/app/db/models.py → specs/gym-management-system/specs/02-functional-requirements.md
- `Customer` --implements--> `REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica`  [INFERRED]
  backend/app/db/models.py → .kiro/requirements.md
- `BR-08: Cumplimiento Ley 1581 de 2012 (Habeas Data, consentimiento y minimización)` --rationale_for--> `Customer`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Transacción atómica ACID de asignación/renovación de membresía, cobro idempotente, recibo consecutivo, asiento contable 1:1 y auditoría** — kiro_design_secuencia_asignacion_pago, specs_gym_management_system_specs_04_use_cases_uc_01_onboarding_payment, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_membership, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction, backend_app_core_audit_record_audit [EXTRACTED 1.00]
- **Transacción ACID atómica de membresía, pago, comprobante e ingreso financiero** — specs_gym_management_system_specs_06_architecture_adr_01, specs_gym_management_system_specs_12_testing_strategy_edge_03, specs_gym_management_system_specs_12_testing_strategy_edge_08, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction [EXTRACTED 1.00]
- **Subsistema desacoplado de impresión térmica (ADR-02, BROWSER_PRINT/ESCPOS, RSK-01/02, EDGE-09)** — specs_gym_management_system_specs_06_architecture_adr_02, specs_gym_management_system_specs_09_ui_ux_specification_thermal_receipt_modal, specs_gym_management_system_specs_12_testing_strategy_edge_09, specs_gym_management_system_specs_13_deployment_strategy_printer_deployment_scenarios, specs_gym_management_system_specs_17_risk_analysis_rsk_01_02_printer, backend_app_modules_payments_printer_dispatch_print, backend_app_db_models_gymsettings [EXTRACTED 1.00]
- **Integridad contable entre pagos de clientes, movimientos financieros, anulaciones y cierres de caja con bloqueo FOR UPDATE** — specs_gym_management_system_specs_05_business_rules_rn_pay_01_04, specs_gym_management_system_specs_05_business_rules_rn_fin_01_03, specs_gym_management_system_specs_04_use_cases_uc_04_void_payment, specs_gym_management_system_specs_04_use_cases_uc_05_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_modules_finance_router_confirm_cash_closing, backend_app_db_models_financialtransaction, backend_app_db_models_cashclosing [INFERRED 0.95]
- **Garantía de evaluación exacta de vigencias y bloqueo de vencidos en zona horaria America/Bogota** — specs_gym_management_system_specs_05_business_rules_rn_time_01_02, specs_gym_management_system_specs_05_business_rules_rn_mem_01, specs_gym_management_system_specs_05_business_rules_rn_mem_02, kiro_design_evaluacion_dinamica_vencimientos, backend_app_core_timezone_today_in_tz, backend_app_core_timezone_calculate_end_date, backend_app_modules_memberships_service_evaluate_membership_status, backend_app_modules_attendance_router_check_in [INFERRED 0.95]
- **Integridad y concurrencia de cierres de caja y anulación de pagos (FOR UPDATE, EDGE-06, EDGE-07, RSK-04)** — specs_gym_management_system_specs_10_security_specification_financial_integrity_rules, specs_gym_management_system_specs_12_testing_strategy_edge_06, specs_gym_management_system_specs_12_testing_strategy_edge_07, specs_gym_management_system_specs_17_risk_analysis_rsk_04_concurrency, backend_app_modules_finance_router_confirm_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_db_models_cashclosing, backend_app_core_audit_record_audit [INFERRED 0.95]

## Communities (35 total, 8 thin omitted)

### Community 0 - "ORM Models, Finance & Audit"
Cohesion: 0.25
Nodes (3): upgrade(), upgrade(), upgrade()

### Community 1 - "Payment"
Cohesion: 0.08
Nodes (25): Payment, build_escpos_bytes(), dispatch_print(), format_html_ticket(), format_text_ticket(), PrintResult, get_receipt(), get_receipt_html() (+17 more)

### Community 2 - "JWT Security & Authentication"
Cohesion: 0.08
Nodes (23): get_settings(), Settings, create_access_token(), create_refresh_token(), create_token(), decode_token(), verify_password(), get_current_user() (+15 more)

### Community 3 - "generate_report"
Cohesion: 0.09
Nodes (27): PaginatedResponse, date_range_bounds_utc(), CashClosing, FinancialTransaction, CashClosingCreate, CategoryCreate, CategoryOut, confirm_cash_closing() (+19 more)

### Community 4 - "memberships/router.py"
Cohesion: 0.07
Nodes (44): record_audit(), Customer, Membership, MembershipPlan, create_customer(), CustomerCreate, CustomerOut, CustomerUpdate (+36 more)

### Community 5 - "Migrations & Gym Settings"
Cohesion: 0.07
Nodes (29): dependencies, lucide-react, react, react-dom, react-router-dom, devDependencies, tailwindcss, @tailwindcss/vite (+21 more)

### Community 6 - "FastAPI Error Envelope & App"
Cohesion: 0.24
Nodes (7): error_response(), get_request_id(), register_exception_handlers(), handle_app_error(), handle_http_exception(), handle_unexpected_error(), handle_validation_error()

### Community 7 - "session.py"
Cohesion: 0.18
Nodes (3): get_db(), client(), db_session()

### Community 8 - "Dashboard & CSV/PDF Reports"
Cohesion: 0.05
Nodes (40): build, depends_on, environment, healthcheck, ports, restart, context, dockerfile (+32 more)

### Community 9 - "Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md)"
Cohesion: 0.25
Nodes (8): Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md), REQ-01: Autenticación JWT/Argon2id y autorización RBAC por rol, REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica, REQ-03: Planes DAYS/MONTHS, evaluación EXPIRED en America/Bogota y renovaciones, REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada, REQ-05: Pagos idempotentes, comprobantes térmicos REC-XXXXXX y anulación auditable, REQ-06: Dashboard operativo y reportes exportables a CSV, REQ-07: Rutinas con historial, contabilidad vinculada 1:1 y cierres de caja FOR UPDATE

### Community 10 - "Users & Roles Management"
Cohesion: 0.22
Nodes (12): hash_password(), Role, create_user(), list_roles(), list_users(), RoleOut, _to_user_out(), update_user() (+4 more)

### Community 11 - "User"
Cohesion: 0.06
Nodes (56): AppError, utc_now(), PaymentAuditLog, PaymentReference, PaymentValidationToken, User, BankMovement, get_payment_provider() (+48 more)

### Community 12 - "Attendance Check-In & Overrides"
Cohesion: 0.12
Nodes (16): compilerOptions, allowImportingTsExtensions, isolatedModules, jsx, lib, module, moduleDetection, moduleResolution (+8 more)

### Community 13 - "Decisiones Confirmadas (impresora general BROWSER_PRINT, local/VPS, override recepcionista, planes día/semana/mes, sin DIAN)"
Cohesion: 0.25
Nodes (7): 06 - Arquitectura del Sistema, Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16), 10 - Especificación de Seguridad e Integridad, 13 - Estrategia de Despliegue e Infraestructura, Topología Docker Compose (db PostgreSQL 16 + backend FastAPI + frontend Nginx), 18 - Preguntas Abiertas y Decisiones Confirmadas, Preguntas Menores Pendientes (pago 100% SUP-04 y mes calendario vs 30 días)

### Community 14 - "Docker Ops & SDD Task Plan"
Cohesion: 0.06
Nodes (34): Catálogo de Endpoints REST /api/v1 y permisos RBAC por operación, Arquitectura Técnica y Referencia de API del Backend (ARCHITECTURE_AND_API.md), Pipeline HTTP: X-Request-ID Middleware → RBAC Router → Servicio Transaccional → Error Envelope, Respaldo automático pg_dump comprimido (permisos 600, retención 30 días), Backend README — Módulos implementados, operación con uv/Docker, tests y backups, docker-compose.yml — Orquestación de contenedores local y VPS, Servicio Docker backend: FastAPI puerto 8000 con healthcheck /health y bootstrap admin, Servicio Docker db: postgres:16-alpine en loopback 127.0.0.1:5439 (TZ America/Bogota) (+26 more)

### Community 15 - "routines/router.py"
Cohesion: 0.16
Nodes (24): CustomerRoutine, Exercise, Routine, assign_routine_to_customer(), AssignRoutineRequest, create_exercise(), create_routine(), ExerciseCreate (+16 more)

### Community 16 - "EARS Functional Requirements"
Cohesion: 0.17
Nodes (12): 02 — Requisitos Funcionales EARS (02-functional-requirements.md), FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR, FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial, FR-DASH-01..04: Dashboard operativo y financiero con filtro de fechas, FR-FIN-01..04 y FR-CSH-01..03: Movimientos financieros vinculados y cierres de caja, FR-MEM-01..07: Planes, cálculo de vigencias, estados ACTIVE/EXPIRING_SOON/EXPIRED y renovaciones, FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm, FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings (+4 more)

### Community 18 - "Overview & User Stories"
Cohesion: 0.20
Nodes (11): 00 — Visión General del Proyecto (00-project-overview.md), 08 - Especificación de API REST (/api/v1), 11 - Requisitos No Funcionales, NFR-PERF-01..03: Latencia búsqueda <=300ms, mutaciones <=500ms, dashboard <=1.0s, 12 - Estrategia de Pruebas, EDGE-01: Renovación antes del vencimiento (inicia end_date + 1), 15 - Plan de Implementación, Fase 0: Fundación Técnica y Base de Datos (+3 more)

### Community 21 - "MVP Scope & Stage Division"
Cohesion: 0.33
Nodes (6): 14 - Alcance del MVP y División por Etapas, Etapa 1: MVP (Autenticación, Clientes, Membresías, Asistencia Manual, Pagos, Impresión, Dashboard), Etapa 2: Gestión deportiva (Rutinas) y financiera (Contabilidad, Cierres de caja, PDF), Fase 1: Seguridad, Clientes y Membresías (Core MVP), Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP), Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)

### Community 23 - "Implementation Roadmap Foundation"
Cohesion: 0.10
Nodes (83): App(), HomeRedirect(), Protected(), Layout(), NAV_ITEMS, QuickCustomer, ReceiptData, ReceiptModal() (+75 more)

### Community 26 - "models.py"
Cohesion: 0.12
Nodes (17): AttendanceRecord, AuditLog, FinancialCategory, GymSettings, PaymentReceipt, Permission, RolePermission, RoutineExercise (+9 more)

### Community 27 - "today_in_tz"
Cohesion: 0.05
Nodes (32): add_months(), calculate_end_date(), day_bounds_utc(), get_zone(), today_in_tz(), AttendanceOut, check_in(), check_out() (+24 more)

### Community 30 - "AttemptLimiter"
Cohesion: 0.18
Nodes (5): AttemptLimiter, 1. Amenazas mitigadas, 2. Flujo de validación, 3. Privacidad y proveedores, Seguridad de Pagos y Vinculación de Referencias

### Community 31 - "04 — Casos de Uso Detallados (04-use-cases.md)"
Cohesion: 0.33
Nodes (6): 04 — Casos de Uso Detallados (04-use-cases.md), UC-01: Alta rápida de cliente + primera membresía + pago + comprobante en transacción única, UC-02: Control de acceso en recepción (Check-in, Check-out y Excepción Manual), UC-03: Renovación de membresía anticipada vs. vencida sin sobrescribir historial, UC-04: Anulación auditable de un pago fuera de cierre de caja, UC-05: Cierre de caja administrativo con bloqueo SELECT FOR UPDATE

### Community 32 - "models.py"
Cohesion: 0.13
Nodes (3): require_permission(), dependency(), user_permission_codes()

### Community 37 - "07 - Diseño de Base de Datos (PostgreSQL 16 3FN)"
Cohesion: 0.50
Nodes (3): 07 - Diseño de Base de Datos (PostgreSQL 16 3FN), NFR-AVAIL-01, NFR-SCALE-01, NFR-REC-01: Operación continua, 5k clientes y backups RPO <=24h, Migraciones Alembic y backups diarios pg_dump con retención 30 días

### Community 40 - "09 - Especificación de UI/UX"
Cohesion: 0.50
Nodes (3): 09 - Especificación de UI/UX, Barra de Acción Rápida en Recepción (Ctrl+K, check-in en <= 3 pasos), NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm

## Knowledge Gaps
- **43 isolated node(s):** `gym-management-backend`, `@types/react`, `@types/react-dom`, `tailwindcss`, `typescript` (+38 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 288 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **8 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `User` to `models.py`, `Payment`, `JWT Security & Authentication`, `generate_report`, `memberships/router.py`, `Users & Roles Management`, `routines/router.py`, `EARS Functional Requirements`, `models.py`, `today_in_tz`?**
  _High betweenness centrality (0.113) - this node is a cross-community bridge._
- **Are the 81 inferred relationships involving `User` (e.g. with `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings` and `Tabla users`) actually correct?**
  _`User` has 81 INFERRED edges - model-reasoned connections that need verification._
- **What connects `gym-management-backend`, `@types/react`, `@types/react-dom` to the rest of the system?**
  _43 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `Payment` be split into smaller, more focused modules?**
  _Cohesion score 0.07897793263646923 - nodes in this community are weakly interconnected._
- **Why does `AppError` connect `User` to `models.py`, `Payment`, `JWT Security & Authentication`, `generate_report`, `memberships/router.py`, `FastAPI Error Envelope & App`, `Users & Roles Management`, `routines/router.py`, `models.py`, `today_in_tz`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **Are the 37 inferred relationships involving `AppError` (e.g. with `check_in()` and `check_out()`) actually correct?**
  _`AppError` has 37 INFERRED edges - model-reasoned connections that need verification._
- **Should `JWT Security & Authentication` be split into smaller, more focused modules?**
  _Cohesion score 0.0803633822501747 - nodes in this community are weakly interconnected._