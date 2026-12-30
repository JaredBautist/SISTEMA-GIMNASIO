# Graph Report - Sistema Gimnasio  (2026-12-30)

## Corpus Check
- Corpus is ~38,417 words - fits in a single context window. You may not need a graph.

## Summary
- 552 nodes · 1700 edges · 26 communities (20 shown, 6 thin omitted)
- Extraction: 83% EXTRACTED · 17% INFERRED · 0% AMBIGUOUS · INFERRED: 292 edges (avg confidence: 0.95)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- ORM Models, Finance & Audit
- Payments & Thermal Printer Port
- JWT Security & Authentication
- Timezone & Pagination Helpers
- Routines, RBAC & Audit Trail
- Migrations & Gym Settings
- FastAPI Error Envelope & App
- Membership Expiration Engine
- Dashboard & CSV/PDF Reports
- Customer Lifecycle & History
- Users & Roles Management
- Plans & Atomic Renewals API
- Attendance Check-In & Overrides
- Architecture, UI/UX & NFR Specs
- Docker Ops & SDD Task Plan
- Kiro Design & ADRs
- EARS Functional Requirements
- Deterministic Business Rules
- Overview & User Stories
- Kiro Requirements & Acceptance
- Business Scope & Compliance
- MVP Scope & Stage Division
- PostgreSQL Backup Automation
- Implementation Roadmap Foundation
- Project Metadata

## God Nodes (most connected - your core abstractions)
1. `User` - 82 edges
2. `AppError` - 59 edges
3. `Customer` - 39 edges
4. `record_audit()` - 35 edges
5. `get_or_create_gym_settings()` - 34 edges
6. `today_in_tz()` - 31 edges
7. `Membership` - 29 edges
8. `Base` - 27 edges
9. `check_in()` - 26 edges
10. `create_payment_in_tx()` - 25 edges

## Surprising Connections (you probably didn't know these)
- `today_in_tz()` --implements--> `RN-TIME-01/02: Zona horaria operativa America/Bogota y almacenamiento TIMESTAMPTZ en UTC`  [INFERRED]
  backend/app/core/timezone.py → specs/gym-management-system/specs/05-business-rules.md
- `ADR-04: Evaluación dinámica y sincronización de estado de membresías` --references--> `today_in_tz()`  [INFERRED]
  specs/gym-management-system/specs/06-architecture.md → backend/app/core/timezone.py
- `Actores del negocio: Administrador, Recepcionista, Entrenador y Cliente indirecto` --conceptually_related_to--> `Role`  [INFERRED]
  specs/gym-management-system/specs/01-business-requirements.md → backend/app/db/models.py
- `User` --implements--> `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings`  [INFERRED]
  backend/app/db/models.py → specs/gym-management-system/specs/02-functional-requirements.md
- `Customer` --implements--> `REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica`  [INFERRED]
  backend/app/db/models.py → .kiro/requirements.md

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Transacción atómica ACID de asignación/renovación de membresía, cobro idempotente, recibo consecutivo, asiento contable 1:1 y auditoría** — kiro_design_secuencia_asignacion_pago, specs_gym_management_system_specs_04_use_cases_uc_01_onboarding_payment, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_membership, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction, backend_app_core_audit_record_audit [EXTRACTED 1.00]
- **Garantía de evaluación exacta de vigencias y bloqueo de vencidos en zona horaria America/Bogota** — specs_gym_management_system_specs_05_business_rules_rn_time_01_02, specs_gym_management_system_specs_05_business_rules_rn_mem_01, specs_gym_management_system_specs_05_business_rules_rn_mem_02, kiro_design_evaluacion_dinamica_vencimientos, backend_app_core_timezone_today_in_tz, backend_app_core_timezone_calculate_end_date, backend_app_modules_memberships_service_evaluate_membership_status, backend_app_modules_attendance_router_check_in [INFERRED 0.95]
- **Integridad contable entre pagos de clientes, movimientos financieros, anulaciones y cierres de caja con bloqueo FOR UPDATE** — specs_gym_management_system_specs_05_business_rules_rn_pay_01_04, specs_gym_management_system_specs_05_business_rules_rn_fin_01_03, specs_gym_management_system_specs_04_use_cases_uc_04_void_payment, specs_gym_management_system_specs_04_use_cases_uc_05_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_modules_finance_router_confirm_cash_closing, backend_app_db_models_financialtransaction, backend_app_db_models_cashclosing [INFERRED 0.95]
- **Transacción ACID atómica de membresía, pago, comprobante e ingreso financiero** — specs_gym_management_system_specs_06_architecture_adr_01, specs_gym_management_system_specs_12_testing_strategy_edge_03, specs_gym_management_system_specs_12_testing_strategy_edge_08, backend_app_modules_memberships_service_create_membership_in_tx, backend_app_modules_payments_service_create_payment_in_tx, backend_app_db_models_payment, backend_app_db_models_paymentreceipt, backend_app_db_models_financialtransaction [EXTRACTED 1.00]
- **Subsistema desacoplado de impresión térmica (ADR-02, BROWSER_PRINT/ESCPOS, RSK-01/02, EDGE-09)** — specs_gym_management_system_specs_06_architecture_adr_02, specs_gym_management_system_specs_09_ui_ux_specification_thermal_receipt_modal, specs_gym_management_system_specs_12_testing_strategy_edge_09, specs_gym_management_system_specs_13_deployment_strategy_printer_deployment_scenarios, specs_gym_management_system_specs_17_risk_analysis_rsk_01_02_printer, backend_app_modules_payments_printer_dispatch_print, backend_app_db_models_gymsettings [EXTRACTED 1.00]
- **Integridad y concurrencia de cierres de caja y anulación de pagos (FOR UPDATE, EDGE-06, EDGE-07, RSK-04)** — specs_gym_management_system_specs_10_security_specification_financial_integrity_rules, specs_gym_management_system_specs_12_testing_strategy_edge_06, specs_gym_management_system_specs_12_testing_strategy_edge_07, specs_gym_management_system_specs_17_risk_analysis_rsk_04_concurrency, backend_app_modules_finance_router_confirm_cash_closing, backend_app_modules_payments_service_void_payment_in_tx, backend_app_db_models_cashclosing, backend_app_core_audit_record_audit [INFERRED 0.95]

## Communities (26 total, 6 thin omitted)

### Community 0 - "ORM Models, Finance & Audit"
Cohesion: 0.06
Nodes (26): AuditLog, CashClosing, FinancialCategory, GymSettings, Membership, MembershipPlan, PaymentReceipt, Permission (+18 more)

### Community 1 - "Payments & Thermal Printer Port"
Cohesion: 0.08
Nodes (29): Payment, build_escpos_bytes(), dispatch_print(), format_html_ticket(), format_text_ticket(), PrintResult, get_receipt(), get_receipt_html() (+21 more)

### Community 2 - "JWT Security & Authentication"
Cohesion: 0.09
Nodes (22): get_settings(), create_access_token(), create_refresh_token(), create_token(), decode_token(), verify_password(), get_current_user(), login() (+14 more)

### Community 3 - "Timezone & Pagination Helpers"
Cohesion: 0.11
Nodes (27): PaginatedResponse, date_range_bounds_utc(), day_bounds_utc(), get_zone(), today_in_tz(), utc_now(), FinancialTransaction, CashClosingCreate (+19 more)

### Community 4 - "Routines, RBAC & Audit Trail"
Cohesion: 0.12
Nodes (29): record_audit(), AppError, CustomerRoutine, Exercise, Routine, RoutineExercise, require_permission(), dependency() (+21 more)

### Community 5 - "Migrations & Gym Settings"
Cohesion: 0.08
Nodes (6): upgrade(), Settings, GymSettingsOut, GymSettingsUpdate, read_settings(), update_settings()

### Community 6 - "FastAPI Error Envelope & App"
Cohesion: 0.11
Nodes (8): error_response(), get_request_id(), register_exception_handlers(), handle_app_error(), handle_http_exception(), handle_unexpected_error(), handle_validation_error(), create_app()

### Community 7 - "Membership Expiration Engine"
Cohesion: 0.09
Nodes (21): add_months(), calculate_end_date(), create_membership_in_tx(), get_current_or_latest_membership(), test_rn_mem_01_daily_weekly_and_monthly_calculations(), REQ-03: Planes DAYS/MONTHS, evaluación EXPIRED en America/Bogota y renovaciones, 04 — Casos de Uso Detallados (04-use-cases.md), UC-01: Alta rápida de cliente + primera membresía + pago + comprobante en transacción única (+13 more)

### Community 8 - "Dashboard & CSV/PDF Reports"
Cohesion: 0.11
Nodes (14): evaluate_membership_status(), _export_csv(), _export_pdf(), generate_report(), get_dashboard_summary(), Catálogo de Endpoints REST /api/v1 y permisos RBAC por operación, Arquitectura Técnica y Referencia de API del Backend (ARCHITECTURE_AND_API.md), Pipeline HTTP: X-Request-ID Middleware → RBAC Router → Servicio Transaccional → Error Envelope (+6 more)

### Community 9 - "Customer Lifecycle & History"
Cohesion: 0.22
Nodes (16): Customer, create_customer(), CustomerCreate, CustomerOut, CustomerUpdate, deactivate_customer(), get_customer(), get_customer_history() (+8 more)

### Community 10 - "Users & Roles Management"
Cohesion: 0.21
Nodes (14): hash_password(), Role, User, create_user(), list_roles(), list_users(), RoleOut, _to_user_out() (+6 more)

### Community 11 - "Plans & Atomic Renewals API"
Cohesion: 0.19
Nodes (14): user_permission_codes(), assign_or_renew_membership(), cancel_membership(), _change_membership_status(), create_plan(), InlinePaymentPayload, list_plans(), MembershipAssignRequest (+6 more)

### Community 12 - "Attendance Check-In & Overrides"
Cohesion: 0.17
Nodes (13): AttendanceRecord, AttendanceOut, check_in(), check_out(), CheckInRequest, list_attendance(), _serialize_attendance(), Tabla attendance_records (índice parcial uq_attendance_open_customer_day) (+5 more)

### Community 13 - "Architecture, UI/UX & NFR Specs"
Cohesion: 0.12
Nodes (13): 06 - Arquitectura del Sistema, Monolito Modular en Capas (FastAPI + React SPA + PostgreSQL 16), 07 - Diseño de Base de Datos (PostgreSQL 16 3FN), 09 - Especificación de UI/UX, Barra de Acción Rápida en Recepción (Ctrl+K, check-in en <= 3 pasos), 10 - Especificación de Seguridad e Integridad, NFR-AVAIL-01, NFR-SCALE-01, NFR-REC-01: Operación continua, 5k clientes y backups RPO <=24h, NFR-MAINT-01..02, NFR-USAB-01, NFR-A11Y-01, NFR-COMP-01..02: Cobertura >=80%, Alembic, 3 clics, WCAG AA, 58/80mm (+5 more)

### Community 14 - "Docker Ops & SDD Task Plan"
Cohesion: 0.27
Nodes (10): Respaldo automático pg_dump comprimido (permisos 600, retención 30 días), Backend README — Módulos implementados, operación con uv/Docker, tests y backups, docker-compose.yml — Orquestación de contenedores local y VPS, Servicio Docker backend: FastAPI puerto 8000 con healthcheck /health y bootstrap admin, Servicio Docker db: postgres:16-alpine en loopback 127.0.0.1:5439 (TZ America/Bogota), Tasks SDD — Estado de implementación verificado (.kiro/specs/gym-management-system/tasks.md), Fase 0 (T-001..T-003): Fundación backend/frontend, Docker Compose, timezone y migración 19 tablas, Fase 2 (T-009..T-013): Payments/Receipts, Attendance, Dashboard/Reports, UI Recepción y Backup pg_dump (+2 more)

### Community 15 - "Kiro Design & ADRs"
Cohesion: 0.22
Nodes (3): Design — Sistema Integral de Gestión de Gimnasios (.kiro/design.md), Secuencia transaccional: Asignación/Renovación + Pago + Comprobante + Auditoría, Fase 1 (T-004..T-008): Auth RBAC, Users/Settings, Customers, Memberships y UI Base

### Community 16 - "EARS Functional Requirements"
Cohesion: 0.25
Nodes (8): 02 — Requisitos Funcionales EARS (02-functional-requirements.md), FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR, FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial, FR-DASH-01..04: Dashboard operativo y financiero con filtro de fechas, FR-MEM-01..07: Planes, cálculo de vigencias, estados ACTIVE/EXPIRING_SOON/EXPIRED y renovaciones, FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm, FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings, FR-RUT-01..04: Catálogo de ejercicios, plantillas de rutinas e historial por cliente

### Community 18 - "Overview & User Stories"
Cohesion: 0.29
Nodes (5): 00 — Visión General del Proyecto (00-project-overview.md), FR-FIN-01..04 y FR-CSH-01..03: Movimientos financieros vinculados y cierres de caja, Historias de administración y entrenamiento (US-DASH, US-RUT, US-FIN, US-CSH, US-REP, US-ADM), 03 — Historias de Usuario (03-user-stories.md), Historias operativas de recepción (US-CLI, US-MEM, US-ATT, US-PAY, US-PRT)

### Community 19 - "Kiro Requirements & Acceptance"
Cohesion: 0.33
Nodes (6): Requirements — Sistema Integral de Gestión de Gimnasios (.kiro/requirements.md), REQ-02: Gestión de clientes, unicidad de documento y desactivación lógica, REQ-04: Control de asistencia manual, excepciones auditadas y bloqueo de doble entrada, REQ-05: Pagos idempotentes, comprobantes térmicos REC-XXXXXX y anulación auditable, REQ-06: Dashboard operativo y reportes exportables a CSV, REQ-07: Rutinas con historial, contabilidad vinculada 1:1 y cierres de caja FOR UPDATE

### Community 21 - "MVP Scope & Stage Division"
Cohesion: 0.33
Nodes (6): 14 - Alcance del MVP y División por Etapas, Etapa 1: MVP (Autenticación, Clientes, Membresías, Asistencia Manual, Pagos, Impresión, Dashboard), Etapa 2: Gestión deportiva (Rutinas) y financiera (Contabilidad, Cierres de caja, PDF), Fase 1: Seguridad, Clientes y Membresías (Core MVP), Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP), Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)

## Knowledge Gaps
- **42 isolated node(s):** `gym-management-backend`, `Fase 3 (T-014..T-016): Rutinas, Finanzas 1:1, Cierres de Caja FOR UPDATE y exportación PDF`, `FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial`, `FR-ATT-01..08: Check-in/out con validación en tiempo real, excepciones auditadas y soporte futuro QR`, `FR-PAY-01..05 y FR-PRT-01..03: Pagos idempotentes, anulaciones y tickets térmicos 58/80mm` (+37 more)
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 153 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `User` connect `Users & Roles Management` to `ORM Models, Finance & Audit`, `Payments & Thermal Printer Port`, `JWT Security & Authentication`, `Timezone & Pagination Helpers`, `Routines, RBAC & Audit Trail`, `Migrations & Gym Settings`, `Membership Expiration Engine`, `Dashboard & CSV/PDF Reports`, `Customer Lifecycle & History`, `Plans & Atomic Renewals API`, `Attendance Check-In & Overrides`, `EARS Functional Requirements`?**
  _High betweenness centrality (0.159) - this node is a cross-community bridge._
- **Are the 64 inferred relationships involving `User` (e.g. with `FR-REP-01..02 y FR-ADM-01..03: Reportes CSV/PDF, autenticación, RBAC y gym_settings` and `Tabla users`) actually correct?**
  _`User` has 64 INFERRED edges - model-reasoned connections that need verification._
- **What connects `gym-management-backend`, `Fase 3 (T-014..T-016): Rutinas, Finanzas 1:1, Cierres de Caja FOR UPDATE y exportación PDF`, `FR-CLI-01..06: CRUD de clientes, unicidad de documento, baja lógica e historial` to the rest of the system?**
  _42 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `ORM Models, Finance & Audit` be split into smaller, more focused modules?**
  _Cohesion score 0.05760905760905761 - nodes in this community are weakly interconnected._
- **Why does `AppError` connect `Routines, RBAC & Audit Trail` to `ORM Models, Finance & Audit`, `Payments & Thermal Printer Port`, `JWT Security & Authentication`, `Timezone & Pagination Helpers`, `FastAPI Error Envelope & App`, `Membership Expiration Engine`, `Dashboard & CSV/PDF Reports`, `Customer Lifecycle & History`, `Users & Roles Management`, `Plans & Atomic Renewals API`, `Attendance Check-In & Overrides`?**
  _High betweenness centrality (0.087) - this node is a cross-community bridge._
- **Are the 28 inferred relationships involving `AppError` (e.g. with `check_in()` and `check_out()`) actually correct?**
  _`AppError` has 28 INFERRED edges - model-reasoned connections that need verification._
- **Should `Payments & Thermal Printer Port` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._