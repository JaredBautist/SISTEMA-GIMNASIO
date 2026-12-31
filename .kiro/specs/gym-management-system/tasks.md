# Tasks — Sistema Integral de Gestión de Gimnasios

> **Carpeta Kiro SDD:** `.kiro/specs/gym-management-system/`  
> **Orden de ejecución:** Dependencias secuenciales; tareas marcadas `[P]` pueden ejecutarse en paralelo dentro de su fase.

---

## Fase 0 — Fundación Técnica y Base de Datos
- [x] **T-001a (Backend)** `[P]` Inicializar estructura `backend/` (FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `pytest` con `uv` Python 3.12).
  - *Check verificado:* Entorno sincronizado y arrancando sin errores.
- [x] **T-001b (Frontend)** `[P]` Inicializar estructura `frontend/` (React, TypeScript, Vite, Tailwind CSS).
  - *Check verificado:* `npm.cmd run build` compila sin errores.
- [x] **T-002** `[P]` Crear `docker-compose.yml` (`db` Postgres 16, `backend`) y `.env.example` compatible con despliegue local y VPS. *(Servicio `frontend` Nginx se añadirá junto con T-001b/T-008).*
  - *Check verificado:* Contenedor `db` Postgres 16 saludable y `GET /health` → `200 OK`.
- [x] **T-003** Implementar `core/timezone.py` (`America/Bogota`), `core/errors.py` (envelope estándar) y migración inicial Alembic con las 19 tablas + script `seed.py` (roles, permisos, `gym_settings`, planes base Día/Semana/Mes, categorías financieras y usuario `ADMIN`). *(Depende de T-001a, T-002)*
  - *Check verificado:* `alembic upgrade head`, `downgrade base`, `upgrade head` y `python -m app.db.seed` ejecutados sin errores en PostgreSQL 16.

---

## Fase 1 — Seguridad, Clientes y Membresías (Core MVP)
- [x] **T-004** Implementar módulo `auth` (`/login`, `/refresh`, `/logout`, `/me`) con Argon2id, JWT y dependencia `require_permission(...)` + rate-limit en login (`429`). *(Depende de T-003)*
  - *Check verificado:* Tests API de login, rotación/revocación refresh, `401`, `403` por rol y `429` pasando.
- [x] **T-005** `[P]` Implementar módulo `users` y `settings` (`GET/PATCH /settings`, CRUD `/users`, `/users/roles`). *(Depende de T-004)*
  - *Check verificado:* Solo `ADMIN` modifica usuarios y `gym_settings`.
- [x] **T-006** `[P]` Implementar módulo `customers` (CRUD, búsqueda por nombre/documento/teléfono, unicidad documento normalizado `409`, desactivación lógica `INACTIVE`, reactivación e historial). *(Depende de T-004)*
  - *Check verificado:* Tests de integración de unicidad y conservación de historial al desactivar.
- [x] **T-007** Implementar módulo `memberships` (`membership_plans` CRUD + `memberships` cálculo `DAYS` inclusivo / `MONTHS` calendario, `RN-MEM-01` a `RN-MEM-06`, renovación anticipada y vencida, suspensión/cancelación). *(Depende de T-006)*
  - *Check verificado:* Tests unitarios e integración `EDGE-01`, `EDGE-02` y `EDGE-10` (1 día, 7 días, fin de mes, `23:30` UTC-5).
- [x] **T-008 (Frontend)** Construir UI Base Frontend: Login, Sidebar por rol, Gestión de Clientes (lista + ficha con pestañas) y Planes/Membresías. *(Depende de T-001b, T-004, T-006, T-007)*
  - *Check verificado:* `npm.cmd run build` (`tsc -b && vite build`) sin errores; diseño responsivo.

---

## Fase 2 — Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP)
- [x] **T-009** Implementar módulo `payments` + `payment_receipts` (registro atómico con membresía, `idempotency_key`, consecutivo sin saltos `REC-XXXXXX`, anulación auditable por `ADMIN`) + puerto `ReceiptPrinter` (`BROWSER_PRINT` + adaptadores `ESCPOS_NETWORK`/`ESCPOS_USB`). *(Depende de T-007)*
  - *Check verificado:* Tests de concurrencia en PostgreSQL `EDGE-03`, `EDGE-07`, `EDGE-08` y fallback de impresión `58mm`/`80mm` (`EDGE-09`).
- [x] **T-010** `[P]` Implementar módulo `attendance` (`check-in` con validación de membresía, bloqueo `422` en vencidos, excepción manual con motivo para `ADMIN`/`RECEPTIONIST`, `check-out`, prevención de doble entrada `409` e índice único parcial). *(Depende de T-007)*
  - *Check verificado:* Tests `EDGE-04` y concurrencia PostgreSQL `EDGE-05`.
- [x] **T-011** `[P]` Implementar `dashboard` (`/dashboard/summary`) y `reports` MVP/Etapa 2 (exportación JSON, CSV UTF-8 y PDF). *(Depende de T-009, T-010)*
  - *Check verificado:* KPIs exactos excluyendo pagos `VOIDED` y ocultando egresos/balance a `RECEPTIONIST`.
- [x] **T-012 (Frontend)** Construir UI Recepción MVP: Buscador rápido global (`Ctrl+K`), pantalla `/attendance` (`<= 3 pasos` + presentes ahora), cobro/renovación + vista previa térmica `58mm`/`80mm` y Dashboard. *(Depende de T-008, T-009, T-010, T-011)*
  - *Check verificado:* `npm.cmd run build` sin errores. *(Pendiente: E2E Playwright contra backend levantado.)*
- [x] **T-013** Configurar script de backup diario `pg_dump` (`backend/scripts/backup_db.sh`) y validar ejecución sobre Docker Compose.
  - *Check verificado:* Respaldo `.dump` generado y verificado contra contenedor `db` PostgreSQL 16.

---

## Fase 3 — Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)
- [x] **T-014a (Backend)** `[P]` Implementar módulo `routines` (`exercises`, `routines`, `customer_routines` con historial sin sobrescritura). *(Depende de T-006)*
  - *Check verificado:* Test de asignación sucesiva por `TRAINER` preservando rutina previa en historial.
- [x] **T-014b (Frontend)** `[P]` Construir vistas UI de Ejercicios y Rutinas para `TRAINER` y `ADMIN`. *(Depende de T-008, T-014a)*
  - *Check verificado:* `npm.cmd run build` sin errores.
- [x] **T-015** Implementar módulo `finance` (`financial_categories`, `financial_transactions` vinculado 1:1 a `payments`, egresos/ingresos manuales y balance) y `cash_closings` (`preview` y confirmación atómica con `SELECT ... FOR UPDATE`). *(Depende de T-009)*
  - *Check verificado:* Tests de integridad financiera y concurrencia PostgreSQL `EDGE-06` (4 hilos simultáneos → 1 cierre `201`, 3 rechazos `409`).
- [x] **T-016a (Backend)** Ampliar Dashboard (egresos/balance mensual para `ADMIN`) y exportación PDF en `/api/v1/reports/{type}?format=pdf`. *(Depende de T-015)*
  - *Check verificado:* Test de generación PDF (`%PDF-`) y balance financiero en verde.
- [x] **T-016b (Frontend)** Construir vistas UI de Finanzas, Cierres de Caja y Reportes ampliados. *(Depende de T-012, T-015, T-016a)*
  - *Check verificado:* `npm.cmd run build` sin errores. *(Pendiente: E2E contra backend levantado.)*
