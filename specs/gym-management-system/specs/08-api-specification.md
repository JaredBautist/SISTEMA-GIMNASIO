# 08 — Especificación de API (`08-api-specification.md`)

API REST JSON bajo prefijo `/api/v1`, documentada automáticamente vía OpenAPI (`/docs`). Todas las fechas/horas se intercambian en formato ISO-8601 (`YYYY-MM-DD` para fechas calendario y `YYYY-MM-DDTHH:MM:SSZ` para timestamps).

---

## 1. Convenciones Generales
- **Autenticación:** Bearer JWT (`Authorization: Bearer <access_token>`).
- **Paginación estándar:** Query params `?page=1&page_size=20`. Respuesta:
  ```json
  { "items": [...], "total": 125, "page": 1, "page_size": 20, "pages": 7 }
  ```
- **Envelope estándar de error:**
  ```json
  {
    "error": {
      "code": "DUPLICATE_DOCUMENT",
      "message": "Ya existe un cliente registrado con ese número de documento.",
      "details": { "existing_customer_id": 42 },
      "request_id": "req_9a8b7c"
    }
  }
  ```
- **Códigos HTTP principales:** `200 OK`, `201 Created`, `400 Bad Request`, `401 Unauthorized`, `403 Forbidden`, `404 Not Found`, `409 Conflict` (duplicados/concurrencia), `422 Unprocessable Entity` (regla de negocio o validación Pydantic).

---

## 2. Endpoints por Módulo

### 2.1. Autenticación (`/api/v1/auth`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `POST` | `/auth/login` | Público | Valida credenciales y retorna `access_token`, `refresh_token` y perfil/permisos del usuario. |
| `POST` | `/auth/refresh` | Público (token) | Renueva el `access_token` usando `refresh_token` válido. |
| `POST` | `/auth/logout` | Autenticado | Revoca el refresh token actual. |
| `GET` | `/auth/me` | Autenticado | Retorna usuario actual, rol y lista de permisos. |

### 2.2. Dashboard (`/api/v1/dashboard`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/dashboard/summary` | `dashboard:read` | Parámetros `?from_date=&to_date=`. Retorna KPIs de clientes, membresías, ingresos del día/periodo, check-ins del día, últimos 10 pagos y últimos 10 accesos (y egresos/balance en Etapa 2 para `ADMIN`). |

### 2.3. Clientes (`/api/v1/customers`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/customers` | `customers:read` | Búsqueda (`?q=` por nombre/documento/teléfono) y filtro (`?status=ACTIVE|INACTIVE`). |
| `POST` | `/customers` | `customers:create` | Crea cliente. Valida documento único (`409` si existe). |
| `GET` | `/customers/{id}` | `customers:read` | Detalle completo del cliente + membresía vigente calculada. |
| `PATCH` | `/customers/{id}` | `customers:update` | Actualiza datos del cliente (auditable). |
| `POST` | `/customers/{id}/deactivate` | `customers:deactivate` | Desactivación lógica (`INACTIVE`). |
| `POST` | `/customers/{id}/reactivate` | `customers:deactivate` | Reactivación (`ACTIVE`). |
| `GET` | `/customers/{id}/history` | `customers:read` | Historial consolidado: membresías, pagos, asistencias y rutinas. |

### 2.4. Planes y Membresías (`/api/v1/membership-plans`, `/api/v1/memberships`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/membership-plans` | `memberships:read` | Lista planes activos (o todos con `?include_inactive=true`). |
| `POST` | `/membership-plans` | `plans:manage` | Crea plan (`name`, `duration_unit`, `duration_value`, `price`). |
| `PATCH` | `/membership-plans/{id}` | `plans:manage` | Edita plan sin alterar `price_snapshot` de membresías pasadas. |
| `GET` | `/memberships` | `memberships:read` | Lista membresías con filtro `?status=ACTIVE|EXPIRING_SOON|EXPIRED|SUSPENDED|CANCELLED&expiring_in_days=5`. |
| `POST` | `/memberships/assign` | `memberships:create` | Asigna o renueva membresía calculando `start_date` y `end_date` según `RN-MEM-03`/`RN-MEM-04`. Puede incluir pago atómico en el mismo payload. |
| `POST` | `/memberships/{id}/suspend` | `memberships:manage` | Suspende membresía con motivo. |
| `POST` | `/memberships/{id}/cancel` | `memberships:manage` | Cancela membresía con motivo. |

### 2.5. Asistencia (`/api/v1/attendance`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/attendance` | `attendance:read` | Historial filtrable por `?customer_id=&from_date=&to_date=&only_open=true&only_exceptions=true`. |
| `POST` | `/attendance/check-in` | `attendance:create` | Body: `{ customer_id, identification_method: "MANUAL", is_exception?: bool, override_reason?: string }`. Valida membresía (`422` si vencida sin excepción) y previene doble entrada (`409` si ya está dentro). |
| `POST` | `/attendance/{id}/check-out` | `attendance:create` | Registra `check_out_at = NOW()`. |

### 2.6. Pagos y Comprobantes (`/api/v1/payments`, `/api/v1/receipts`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/payments` | `payments:read` | Lista pagos con filtros `?from_date=&to_date=&customer_id=&method=&status=`. |
| `POST` | `/payments` | `payments:create` | Requiere header o campo `idempotency_key` (UUID). Crea pago y `payment_receipt`. |
| `POST` | `/payments/{id}/void` | `payments:void` | Solo `ADMIN`. Body `{ void_reason }`. Valida que no esté en cierre de caja confirmado. |
| `GET` | `/receipts/{payment_id}` | `payments:read` | Retorna datos formateados del comprobante para vista previa/impresión. |
| `POST` | `/receipts/{payment_id}/print` | `receipts:print` | Envía ticket al adaptador de impresora térmica configurado y actualiza `print_status`. |

### 2.7. Rutinas (Etapa 2: `/api/v1/exercises`, `/api/v1/routines`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` / `POST` | `/exercises` | `routines:read` / `routines:manage` | Catálogo de ejercicios por grupo muscular. |
| `GET` / `POST` / `PATCH` | `/routines` | `routines:read` / `routines:manage` | Plantillas de rutinas con lista de ejercicios (`sets`, `reps`, `rest_seconds`). |
| `POST` | `/customers/{id}/routines` | `routines:assign` | Asigna rutina a cliente manteniendo historial (`is_active = false` en la anterior). |

### 2.8. Contabilidad Básica y Cierres (Etapa 2: `/api/v1/finance`, `/api/v1/cash-closings`)
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` / `POST` | `/finance/categories` | `finance:read` / `finance:manage` | Categorías de ingresos y egresos. |
| `GET` / `POST` | `/finance/transactions` | `finance:read` / `finance:manage` | Lista movimientos y registra egresos o ingresos adicionales. |
| `GET` | `/finance/balance` | `finance:read` | Resumen de ingresos, egresos y balance neto por periodo. |
| `GET` | `/cash-closings/preview` | `cash_closings:manage` | Precalcula movimientos abiertos (`cash_closing_id IS NULL`) en un rango. |
| `POST` | `/cash-closings` | `cash_closings:manage` | Confirma cierre atómico y bloquea movimientos incluidos. |
| `GET` | `/cash-closings` | `cash_closings:read` | Historial de cierres confirmados. |

### 2.9. Reportes, Usuarios y Configuración
| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| `GET` | `/reports/{type}` | `reports:read` | Tipos: `customers`, `memberships`, `payments`, `attendance`, `finance`. Soporta `?format=json|csv|pdf`. |
| `GET` / `POST` / `PATCH` | `/users` | `users:manage` | Administración de usuarios y roles. |
| `GET` / `PATCH` | `/settings` | `settings:read` / `settings:manage` | Lectura y actualización de `gym_settings`. |
