# 10 — Especificación de Seguridad e Integridad (`10-security-specification.md`)

## 1. Autenticación y Gestión de Sesiones
- **Hashing de contraseñas:** `Argon2id` (preferido, vía `pwdlib` / `argon2-cffi`) o `bcrypt` (cost >= 12). Nunca almacenar contraseñas en texto plano ni MD5/SHA.
- **Política de contraseñas:** Mínimo 8 caracteres, combinación recomendada de letras y números.
- **Tokens JWT:**
  - `access_token`: JWT firmado (`HS256` o `EdDSA`) de vida corta (**30 minutos**). Contiene `sub` (user_id), `role` y `exp`.
  - `refresh_token`: Vida de **8 horas** (jornada laboral) o 7 días configurable, rotado/revocable al cerrar sesión (`logout`) o desactivar usuario.
- **Protección contra fuerza bruta:** Límite de intentos en `/auth/login` (ej. 5 intentos fallidos por IP/usuario en 5 minutos → bloqueo temporal HTTP `429`).

---

## 2. Autorización Basada en Roles (Matriz RBAC)

| Permiso | Descripción | ADMIN | RECEPTIONIST | TRAINER |
|---|---|---|---|---|
| `dashboard:read` | Ver indicadores del dashboard | Sí | Sí (sin egresos/balance) | No |
| `customers:read` | Consultar clientes e historial | Sí | Sí | Sí (solo activos/asignados) |
| `customers:create` | Registrar nuevos clientes | Sí | Sí | No |
| `customers:update` | Editar datos de clientes | Sí | Sí | No |
| `customers:deactivate` | Desactivar / reactivar clientes | Sí | No | No |
| `plans:manage` | Crear/editar planes y tarifas | Sí | No | No |
| `memberships:read` | Consultar membresías y vencimientos | Sí | Sí | No |
| `memberships:create` | Asignar / renovar membresías | Sí | Sí | No |
| `memberships:manage` | Suspender / cancelar membresías | Sí | No | No |
| `attendance:read` | Ver historial de asistencias | Sí | Sí | No |
| `attendance:create` | Registrar entradas y salidas | Sí | Sí | No |
| `attendance:override` | Autorizar excepción de ingreso | Sí | Sí (configurable) | No |
| `payments:read` | Consultar pagos y recibos | Sí | Sí | No |
| `payments:create` | Registrar pagos | Sí | Sí | No |
| `payments:void` | Anular pagos | Sí | No | No |
| `receipts:print` | Imprimir comprobantes | Sí | Sí | No |
| `routines:read` | Consultar ejercicios y rutinas | Sí | No | Sí |
| `routines:manage` | Crear/editar ejercicios y rutinas | Sí | No | Sí |
| `routines:assign` | Asignar rutinas a clientes | Sí | No | Sí |
| `finance:read` / `manage` | Ver y registrar ingresos/egresos | Sí | No | No |
| `cash_closings:read` / `manage` | Ver y confirmar cierres de caja | Sí | No | No |
| `reports:read` | Consultar/exportar reportes | Sí | Parcial (operativos) | No |
| `users:manage` | Administrar usuarios y roles | Sí | No | No |
| `settings:read` / `manage` | Ver/editar `gym_settings` | Sí | Solo lectura básica | No |

> **Regla de oro:** La verificación de permisos se ejecuta en **cada endpoint del backend** mediante dependencias FastAPI (`require_permission("...")`), nunca solo ocultando botones en React.

---

## 3. Reglas de Integridad Financiera y Operativa
1. **Prevención de pagos duplicados:** Clave `idempotency_key` única en `payments` (`UNIQUE` en PostgreSQL) + bloqueo de doble envío en frontend.
2. **Inmutabilidad histórica:**
   - Las membresías renovadas crean nuevas filas; nunca se sobreescriben fechas de membresías pasadas.
   - Los pagos anulados permanecen como `VOIDED` con usuario y motivo.
   - Los movimientos financieros incluidos en un `cash_closing` confirmado quedan bloqueados (`cash_closing_id IS NOT NULL`) contra edición o anulación.
3. **Concurrencia en cierres de caja:** Uso de `BEGIN ... SELECT ... FOR UPDATE` en PostgreSQL para evitar que dos cierres concurrentes tomen el mismo movimiento.
4. **Validación estricta de entradas:** Esquemas Pydantic v2 en backend (tipos, rangos `amount > 0`, longitudes máximas, saneamiento de strings) + validación SQL (`CHECK`, `UNIQUE`, `FK`).
5. **Auditoría (`audit_logs`):** Toda operación crítica (`LOGIN_FAILED`, `CUSTOMER_CREATED`, `CUSTOMER_DEACTIVATED`, `MEMBERSHIP_CANCELLED`, `ATTENDANCE_OVERRIDE`, `PAYMENT_VOIDED`, `CASH_CLOSING_CONFIRMED`, `SETTINGS_UPDATED`) escribe un registro inmutable con `user_id`, `action`, `entity_type`, `entity_id`, `old_values`, `new_values` y timestamp.

---

## 4. Protección de Datos Personales (Ley 1581 de 2012 — Colombia)
- **Minimización:** Solo se solicitan datos operativos necesarios (nombre, documento, teléfono; correo, dirección, nacimiento y foto son opcionales). No se almacenan datos médicos sensibles, ni información de tarjetas/cuentas bancarias de clientes.
- **Consentimiento informado:** Campo booleano `data_consent` y `data_consent_at` en `customers` para dejar constancia de autorización de tratamiento de datos.
- **Seguridad en tránsito y reposo:**
  - Tránsito cifrado obligatorio mediante **HTTPS/TLS** (Nginx / proxy inverso) en producción.
  - Backups cifrados o almacenados en ubicación con acceso restringido solo al administrador.
- **Gestión de errores sin fugas:** En producción, las excepciones no controladas devuelven un mensaje genérico con `request_id` (nunca stack traces ni consultas SQL al cliente).
