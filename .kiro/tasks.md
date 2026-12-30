# Tasks — Sistema Integral de Gestión de Gimnasios

> **Carpeta Kiro SDD:** `.kiro/specs/gym-management-system/`  
> **Orden de ejecución:** Dependencias secuenciales; tareas marcadas `[P]` pueden ejecutarse en paralelo dentro de su fase.

---

## Fase 0 — Fundación Técnica y Base de Datos
- **T-001** `[P]` Inicializar estructura `backend/` (FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, `pytest`) y `frontend/` (React, TypeScript, Vite, Tailwind CSS).
  - *Check:* Ambos proyectos compilan/arrancan sin errores.
- **T-002** `[P]` Crear `docker-compose.yml` (`db` Postgres 16, `backend`, `frontend` Nginx) y `.env.example` compatible con despliegue local y VPS.
  - *Check:* `docker compose up -d` levanta `db` y `backend` con `GET /health` → `200 OK`.
- **T-003** Implementar `core/timezone.py` (`America/Bogota`), `core/errors.py` (envelope estándar) y migración inicial Alembic con las 19 tablas + script `seed.py` (roles, permisos, `gym_settings`, planes base Día/Semana/Mes y usuario `ADMIN`). *(Depende de T-001, T-002)*
  - *Check:* `alembic upgrade head` y `seed.py` idempotente sin errores.

---

## Fase 1 — Seguridad, Clientes y Membresías (Core MVP)
- **T-004** Implementar módulo `auth` (`/login`, `/refresh`, `/logout`, `/me`) con Argon2id, JWT y dependencia `require_permission(...)` + rate-limit en login. *(Depende de T-003)*
  - *Check:* Tests API de login, refresh, `401` y `403` por rol.
- **T-005** `[P]` Implementar módulo `users` y `settings` (`GET/PATCH /settings`, CRUD `/users`). *(Depende de T-004)*
  - *Check:* Solo `ADMIN` puede modificar usuarios y `gym_settings`.
- **T-006** `[P]` Implementar módulo `customers` (CRUD, búsqueda por nombre/documento/teléfono, unicidad documento `409`, desactivación lógica `INACTIVE`, historial). *(Depende de T-004)*
  - *Check:* Tests de integración de unicidad y conservación de historial al desactivar.
- **T-007** Implementar módulo `memberships` (`membership_plans` CRUD + `memberships` cálculo `DAYS`/`MONTHS`, `RN-MEM-01` a `RN-MEM-06`, renovación anticipada y vencida, suspensión/cancelación). *(Depende de T-006)*
  - *Check:* Tests unitarios de `EDGE-01`, `EDGE-02` y `EDGE-10` (1 día, 7 días, fin de mes, `23:30` UTC-5).
- **T-008** Construir UI Base Frontend: Login, Sidebar por rol, Gestión de Clientes (lista + ficha con pestañas) y Planes/Membresías. *(Depende de T-004, T-006, T-007)*
  - *Check:* Flujo completo navegable en desktop y móvil (`375px`).

---

## Fase 2 — Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP)
- **T-009** Implementar módulo `payments` + `payment_receipts` (registro atómico con membresía, `idempotency_key`, consecutivo `REC-XXXXXX`, anulación auditable por `ADMIN`) + puerto `ReceiptPrinter` (`BROWSER_PRINT` + adaptador `ESCPOS` opcional). *(Depende de T-007)*
  - *Check:* Tests de concurrencia `EDGE-03`, `EDGE-07`, `EDGE-08` y mock de impresión `58mm`/`80mm` (`EDGE-09`).
- **T-010** `[P]` Implementar módulo `attendance` (`check-in` con validación de membresía, bloqueo `422` en vencidos, excepción manual con motivo para `ADMIN`/`RECEPTIONIST`, `check-out`, prevención de doble entrada `409`). *(Depende de T-007)*
  - *Check:* Tests de `EDGE-04` y `EDGE-05`.
- **T-011** `[P]` Implementar `dashboard` (`/dashboard/summary`) y `reports` MVP (exportación CSV UTF-8). *(Depende de T-009, T-010)*
  - *Check:* KPIs exactos excluyendo pagos `VOIDED`.
- **T-012** Construir UI Recepción MVP: Buscador rápido global (`Ctrl+K`), pantalla `/attendance` (`<= 3 pasos` + presentes ahora), cobro/renovación + vista previa térmica `58mm`/`80mm` y Dashboard. *(Depende de T-008, T-009, T-010, T-011)*
  - *Check:* Pruebas E2E Playwright desktop y móvil cubriendo alta, cobro, check-in, excepción y anulación.
- **T-013** Configurar script de backup diario `pg_dump` y validar despliegue limpio con Docker Compose. *(Depende de T-012)*
  - *Check:* Simulacro de backup y restauración exitoso.

---

## Fase 3 — Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)
- **T-014** `[P]` Implementar módulo `routines` (`exercises`, `routines`, `customer_routines` con historial sin sobrescritura) y vistas UI para `TRAINER`. *(Depende de T-006)*
  - *Check:* Test de asignación sucesiva preservando rutina previa en historial.
- **T-015** Implementar módulo `finance` (`financial_categories`, `financial_transactions` vinculado 1:1 a `payments`, egresos/ingresos manuales y balance) y `cash_closings` (`preview` y confirmación atómica con `FOR UPDATE`). *(Depende de T-009)*
  - *Check:* Tests de integridad financiera y concurrencia `EDGE-06`.
- **T-016** Ampliar Dashboard (egresos/balance mensual), reportes PDF y vistas UI de Finanzas y Cierres de Caja. *(Depende de T-015)*
  - *Check:* E2E de registro de egreso, cierre de caja y exportación PDF.
