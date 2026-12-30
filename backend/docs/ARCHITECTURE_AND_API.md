# Arquitectura Técnica y Referencia de API del Backend

Este documento describe el diseño interno implementado en `backend/` y su correspondencia directa con las especificaciones de `specs/` y `.kiro/specs/gym-management-system/`.

---

## 1. Capas y Flujo de Petición
1. **Middleware HTTP (`app/main.py`):** Asigna/propaga `X-Request-ID` y emite un log estructurado JSON con método, ruta, código HTTP y latencia en milisegundos (`NFR-OBS-01`).
2. **Router & Dependencias RBAC (`modules/*/router.py`, `modules/auth/deps.py`):** Valida el esquema de entrada con Pydantic v2 y verifica el permiso exacto (`require_permission("modulo:accion")`) contra los permisos del rol activo en base de datos.
3. **Servicios Transaccionales (`modules/*/service.py`):** Ejecutan las reglas de negocio (`RN-*`) dentro de una única sesión/transacción SQLAlchemy, escribiendo en `audit_logs` antes del `COMMIT`.
4. **Manejador Global de Errores (`core/errors.py`):** Convierte cualquier `AppError`, `HTTPException`, `RequestValidationError` o fallo inesperado en el envelope estándar:
   ```json
   {
     "error": {
       "code": "MEMBERSHIP_NOT_ACTIVE",
       "message": "Ingreso bloqueado: membresía en estado EXPIRED. Requiere renovar o autorizar excepción.",
       "details": { "membership_status": "EXPIRED", "end_date": "2026-03-20" },
       "request_id": "req_a1b2c3d4e5f6"
     }
   }
   ```

---

## 2. Garantías de Integridad Implementadas

| Regla / Riesgo | Mecanismo en Backend |
|---|---|
| **Zona horaria Colombia (`RN-TIME-01/02`)** | Timestamps persistidos en UTC (`TIMESTAMPTZ`); vigencias y cortes calculados con `core/timezone.py` sobre `gym_settings.timezone` (`America/Bogota`). |
| **Planes Día / Semana / Mes (`RN-MEM-01`)** | `DAYS` usa `start_date + (duration_value - 1)` (1 día vence hoy a las `23:59:59`); `MONTHS` usa calendario ajustando fin de mes (31 ene → 28/29 feb). |
| **Cero vencidos activos (`RN-MEM-02`)** | `evaluate_membership_status()` evalúa `today > end_date` en cada lectura y validación de acceso. |
| **Idempotencia de cobros (`RN-PAY-03`)** | Columna `payments.idempotency_key UNIQUE` + bloqueo `FOR UPDATE` sobre `gym_settings(id=1)` para numeración consecutiva `REC-XXXXXX`. |
| **No duplicidad contable (`RN-FIN-01`)** | `create_payment_in_tx()` crea automáticamente la fila 1:1 en `financial_transactions` (`payment_id UNIQUE`) bajo la categoría de sistema `Pagos de Clientes` (bloqueada para inserción manual). |
| **Bloqueo de cierres de caja (`RN-FIN-02`)** | `POST /api/v1/cash-closings` usa `SELECT ... FOR UPDATE` sobre transacciones abiertas (`cash_closing_id IS NULL`); una vez cerradas, `void_payment_in_tx()` impide su anulación directa (`422 PAYMENT_IN_CLOSED_CASH`). |
| **Impresión híbrida (`ADR-02`)** | `BROWSER_PRINT` genera HTML `@page { size: 58mm|80mm auto }` apto para VPS o local; `ESCPOS_NETWORK` y `ESCPOS_USB` envían comandos ESC/POS y degradan limpiamente a vista navegador si la impresora falla. |

---

## 3. Catálogo de Endpoints Implementados (`/api/v1`)

### Autenticación (`/auth`)
- `POST /api/v1/auth/login` — Emite `access_token`, `refresh_token` y perfil con permisos.
- `POST /api/v1/auth/refresh` — Rota el refresh token y revoca el anterior.
- `POST /api/v1/auth/logout` — Revoca el refresh token activo.
- `GET /api/v1/auth/me` — Perfil y permisos del usuario autenticado.

### Usuarios y Configuración (`/users`, `/settings`)
- `GET /api/v1/users/roles` (`users:manage`) — Lista roles del sistema.
- `GET /api/v1/users` / `POST /api/v1/users` / `PATCH /api/v1/users/{id}` (`users:manage`).
- `GET /api/v1/settings` (`settings:read`) / `PATCH /api/v1/settings` (`settings:manage`).

### Clientes (`/customers`)
- `GET /api/v1/customers?q=&status=&page=1&page_size=20` (`customers:read`).
- `POST /api/v1/customers` (`customers:create`) — Normaliza documento y valida unicidad (`409`).
- `GET /api/v1/customers/{id}` (`customers:read`) — Incluye `current_membership` evaluada hoy.
- `PATCH /api/v1/customers/{id}` (`customers:update`).
- `POST /api/v1/customers/{id}/deactivate` / `POST /api/v1/customers/{id}/reactivate` (`customers:deactivate`).
- `GET /api/v1/customers/{id}/history` (`customers:read`) — Membresías, pagos, asistencias y rutinas.

### Planes y Membresías (`/membership-plans`, `/memberships`)
- `GET /api/v1/membership-plans` (`memberships:read`) / `POST` & `PATCH /{id}` (`plans:manage`).
- `GET /api/v1/memberships?status=&customer_id=&expiring_in_days=` (`memberships:read`).
- `POST /api/v1/memberships/assign` (`memberships:create` + `payments:create` si incluye `payment` atómico).
- `POST /api/v1/memberships/{id}/suspend` / `POST /api/v1/memberships/{id}/cancel` (`memberships:manage`).

### Asistencia (`/attendance`)
- `GET /api/v1/attendance?customer_id=&from_date=&to_date=&only_open=&only_exceptions=` (`attendance:read`).
- `POST /api/v1/attendance/check-in` (`attendance:create`, y `attendance:override` si `is_exception=true`).
- `POST /api/v1/attendance/{id}/check-out` (`attendance:create`).

### Pagos y Comprobantes (`/payments`, `/receipts`)
- `GET /api/v1/payments` (`payments:read`).
- `POST /api/v1/payments` (`payments:create`, requiere `idempotency_key` en body o header `Idempotency-Key`).
- `POST /api/v1/payments/{id}/void` (`payments:void`, solo `ADMIN`).
- `GET /api/v1/receipts/{payment_id}` / `GET /api/v1/receipts/{payment_id}/html` (`payments:read`).
- `POST /api/v1/receipts/{payment_id}/print` (`receipts:print`).

### Rutinas (`/exercises`, `/routines`, `/customers/{id}/routines`)
- `GET /api/v1/exercises` (`routines:read`) / `POST` & `PATCH /{id}` (`routines:manage`).
- `GET /api/v1/routines` & `GET /{id}` (`routines:read`) / `POST` & `PATCH /{id}` (`routines:manage`).
- `GET /api/v1/customers/{id}/routines` (`routines:read`) / `POST /api/v1/customers/{id}/routines` (`routines:assign`).

### Contabilidad y Cierres de Caja (`/finance`, `/cash-closings`)
- `GET /api/v1/finance/categories` (`finance:read`) / `POST` (`finance:manage`).
- `GET /api/v1/finance/transactions` (`finance:read`) / `POST` (`finance:manage`).
- `GET /api/v1/finance/balance?from_date=&to_date=` (`finance:read`).
- `GET /api/v1/cash-closings/preview?from_date=&to_date=` (`cash_closings:manage`).
- `POST /api/v1/cash-closings` (`cash_closings:manage`) / `GET /api/v1/cash-closings` (`cash_closings:read`).

### Dashboard y Reportes (`/dashboard`, `/reports`)
- `GET /api/v1/dashboard/summary?from_date=&to_date=` (`dashboard:read`).
- `GET /api/v1/reports/{customers|memberships|payments|attendance|visit-frequency|finance}?format=json|csv|pdf` (`reports:read`).
