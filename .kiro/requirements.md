# Requirements — Sistema Integral de Gestión de Gimnasios

> **Carpeta Kiro SDD:** `.kiro/specs/gym-management-system/`  
> **Fuente de verdad ampliada:** [`specs/`](../../../specs/00-project-overview.md)

---

## 1. Propósito y Alcance
Construir una aplicación web responsiva para administrar un gimnasio de barrio pequeño o mediano (sede única), desplegable indistintamente en **servidor local** o **VPS en la nube**, que centralice:
- **MVP:** Autenticación y roles (`ADMIN`, `RECEPTIONIST`, `TRAINER`), gestión de clientes, planes (día/semana/mes completo), membresías y vencimientos (`America/Bogota`), control de asistencia manual (con excepciones auditadas), pagos con idempotencia, comprobantes térmicos (`58mm`/`80mm` vía navegador + adaptador ESC/POS opcional), Dashboard operativo y exportación CSV.
- **Etapa 2:** Rutinas y ejercicios con historial por cliente, contabilidad básica (ingresos/egresos sin duplicar pagos), cierres de caja atómicos y reportes PDF.

### Exclusiones explícitas
- Facturación electrónica o documento equivalente POS ante la **DIAN** (todo comprobante es soporte interno no tributario).
- Torniquetes, biometría (huella/facial) y lectura **QR** (solo arquitectura preparada en asistencia).
- Multi-sede, pasarelas de pago en línea, notificaciones automáticas (WhatsApp/SMS/Email) y portal/app móvil para clientes.
- Microservicios, Kubernetes o Redis.

---

## 2. Requisitos Funcionales y Criterios de Aceptación (EARS)

### REQ-01: Autenticación y RBAC (MVP)
- **REQ-01.1:** WHEN un usuario envía credenciales válidas a `/api/v1/auth/login`, the system SHALL emitir `access_token` (30 min) y `refresh_token` (8 h) con su rol y permisos.
  - *Check:* Test API de login exitoso (`200`), credenciales inválidas (`401`) y rate-limit (`429`).
- **REQ-01.2:** WHEN un usuario invoca un endpoint fuera de su matriz RBAC (ej. `RECEPTIONIST` intentando anular un pago o `TRAINER` consultando finanzas), the system SHALL rechazar la petición con `403 Forbidden`.
  - *Check:* Suite parametrizada `pytest` de permisos por rol.

### REQ-02: Gestión de Clientes (MVP)
- **REQ-02.1:** WHEN se registra un cliente con documento ya existente (activo o inactivo), the system SHALL rechazar la operación con `409 Conflict`.
  - *Check:* Test de integración verificando restricción `UNIQUE` en `document_number`.
- **REQ-02.2:** WHEN se busca un cliente por nombre, apellido, documento o teléfono, the system SHALL retornar coincidencias en `<= 300 ms` (p95) y mostrar su ficha con historial completo.
  - *Check:* Test API de búsqueda con datos semilla.
- **REQ-02.3:** WHEN un `ADMIN` desactiva un cliente con historial, the system SHALL marcar `status = INACTIVE` sin eliminar sus membresías, pagos o asistencias.
  - *Check:* Test de integración verificando conservación de registros hijos.

### REQ-03: Planes y Membresías (MVP)
- **REQ-03.1:** WHEN se asigna un plan en `DAYS` (ej. 1 día = pase diario, 7 días = semana), the system SHALL calcular `end_date = start_date + (duration_value - 1) días` (válido hasta `23:59:59` hora `America/Bogota`).
  - *Check:* Test unitario con `duration_value=1` (vence el mismo día) y `duration_value=7` (7 días inclusive).
- **REQ-03.2:** WHEN se asigna un plan en `MONTHS` (ej. 1 mes), the system SHALL calcular `end_date = add_months(start_date, duration_value)`.
  - *Check:* Test unitario incluyendo fin de mes (ej. 31 enero → 28/29 febrero).
- **REQ-03.3:** WHILE `today_in_gym_tz() > end_date`, the system SHALL evaluar el estado efectivo como `EXPIRED` y nunca como `ACTIVE`.
  - *Check:* Test unitario de zona horaria a las `23:30` UTC-5 (`EDGE-10`).
- **REQ-03.4:** WHEN se renueva una membresía vigente (`today <= current.end_date`), the system SHALL crear una **nueva** fila con `start_date = current.end_date + 1 día` manteniendo intacta la anterior; IF ya venció, `start_date = today`.
  - *Check:* Tests de integración `EDGE-01` y `EDGE-02`.

### REQ-04: Control de Asistencia (MVP)
- **REQ-04.1:** IF el cliente tiene membresía `ACTIVE` o `EXPIRING_SOON` y no tiene entrada abierta hoy, WHEN recepción registra check-in, the system SHALL crear `attendance_records` con `identification_method = MANUAL`.
  - *Check:* Test API + E2E (`<= 3 pasos` desde buscador).
- **REQ-04.2:** IF el cliente tiene membresía `EXPIRED`/`SUSPENDED`/`CANCELLED` o sin membresía, WHEN se intenta check-in normal, the system SHALL bloquear con `422` y exigir `is_exception = true` + `override_reason` (permitido a `ADMIN` y `RECEPTIONIST`) auditado en `audit_logs`.
  - *Check:* Test API `EDGE-04`.
- **REQ-04.3:** IF el cliente ya tiene un registro abierto (`check_out_at IS NULL`) en la fecha operativa actual, WHEN se intenta otro check-in, the system SHALL rechazar con `409 Conflict`.
  - *Check:* Test de concurrencia `EDGE-05`.

### REQ-05: Pagos e Impresión Térmica (MVP)
- **REQ-05.1:** WHEN se envía `POST /api/v1/payments` con una `idempotency_key` repetida, the system SHALL retornar el pago original sin crear duplicados.
  - *Check:* Test de concurrencia con `asyncio.gather` (`EDGE-03`).
- **REQ-05.2:** WHEN un pago `COMPLETED` se confirma, the system SHALL generar un comprobante secuencial único (`REC-XXXXXX`) con leyenda *"Comprobante interno de pago — No válido como factura electrónica de venta"* y formato `58mm`/`80mm`.
  - *Check:* Test unitario/integración de recibo e impresión (`BROWSER_PRINT` + mock `ESCPOS`).
- **REQ-05.3:** WHEN un `ADMIN` anula un pago fuera de cierre de caja con motivo obligatorio, the system SHALL marcarlo `VOIDED`, auditar en `audit_logs` y cancelar la membresía originada por ese pago.
  - *Check:* Test de integración `EDGE-07`.

### REQ-06: Dashboard y Reportes MVP
- **REQ-06.1:** WHEN `ADMIN` o `RECEPTIONIST` consulta `/dashboard/summary`, the system SHALL mostrar totales exactos del día/mes (excluyendo pagos `VOIDED`) y permitir exportar reportes operativos a CSV.
  - *Check:* Test API de agregación y descarga CSV UTF-8.

### REQ-07: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)
- **REQ-07.1:** WHEN un `TRAINER` asigna una rutina a un cliente, the system SHALL desactivar la asignación previa (`is_active = false`) sin borrar historial.
  - *Check:* Test de integración de historial de rutinas.
- **REQ-07.2:** WHEN se registra un pago `COMPLETED`, the system SHALL vincularlo 1:1 en `financial_transactions` vía `payment_id` sin doble digitación ni doble conteo con egresos/ingresos manuales.
  - *Check:* Test de integridad financiera.
- **REQ-07.3:** WHEN un `ADMIN` confirma un cierre de caja, the system SHALL bloquear con `SELECT ... FOR UPDATE` las transacciones abiertas incluidas (`cash_closing_id`), impidiendo su reutilización o anulación posterior.
  - *Check:* Test de concurrencia `EDGE-06`.
