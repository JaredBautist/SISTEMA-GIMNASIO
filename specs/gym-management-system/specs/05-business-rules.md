# 05 — Reglas de Negocio (`05-business-rules.md`)

Este documento define las reglas de negocio deterministas (`RN-*`) que el backend debe hacer cumplir independientemente de lo que envíe el frontend.

---

## 1. Zona horaria y manejo de fechas (`RN-TIME`)
- **RN-TIME-01 (Zona horaria única del establecimiento):** Todas las fechas operativas (fecha actual, vencimientos, asistencias del día, cortes de caja) se calculan respecto a la zona horaria configurada en `gym_settings.timezone` (por defecto `America/Bogota`, UTC-5).
- **RN-TIME-02 (Almacenamiento vs. cálculo):** Las marcas de tiempo (`created_at`, `paid_at`, `check_in_at`, `check_out_at`) se almacenan en **UTC** en PostgreSQL (`TIMESTAMPTZ`). Las fechas calendario de vigencia de membresía (`start_date`, `end_date`) se almacenan como `DATE` en la zona horaria del gimnasio.

---

## 2. Clientes (`RN-CLI`)
- **RN-CLI-01 (Unicidad por documento):** No pueden existir dos clientes con el mismo `document_number` normalizado (sin espacios ni guiones), incluso si uno está `INACTIVE`.
- **RN-CLI-02 (Borrado lógico obligatorio):** Un cliente con al menos una membresía, pago o asistencia histórica **nunca** se elimina físicamente. Se marca como `status = INACTIVE` y `deleted_at = NOW()`.
- **RN-CLI-03 (Cliente inactivo):** Un cliente `INACTIVE` no puede registrar asistencias ni recibir nuevas membresías hasta ser reactivado por un usuario autorizado.

---

## 3. Membresías y Vencimientos (`RN-MEM`)
- **RN-MEM-01 (Cálculo de fecha de vencimiento):**
  - La vigencia incluye el día de inicio (`start_date`) y expira al finalizar `end_date` (`23:59:59` en la zona horaria del gimnasio).
  - Para planes en **`DAYS`** (ej. Pase diario = `1` día, Semana = `7` días, Quincena = `15` días): `end_date = start_date + timedelta(days=duration_value - 1)`. Así, un pase de **1 día** que inicia hoy vence hoy mismo a las `23:59:59`; una semana de **7 días** que inicia el lunes vence el domingo.
  - Para planes en **`MONTHS`** (ej. Mes completo = `1` mes): `end_date = add_months(start_date, duration_value)` (ej. 15 de marzo → 15 de abril; si inicia el 31 de enero → último día de febrero).
- **RN-MEM-02 (Cálculo de días restantes y estado efectivo):**
  - Sea `today` la fecha actual en la zona horaria del gimnasio:
  - Si `status` persistido es `SUSPENDED` o `CANCELLED`, el estado efectivo es ese mismo.
  - Si `today > end_date`, el estado efectivo es `EXPIRED` (Vencida), `remaining_days = 0` (o negativo informativo como días de mora, pero nunca activo).
  - Si `today <= end_date`: `remaining_days = (end_date - today).days`.
    - Si `remaining_days <= gym_settings.expiring_soon_days` (por defecto `5`), el estado efectivo es `EXPIRING_SOON`.
    - En caso contrario, el estado efectivo es `ACTIVE`.
  - **Regla crítica:** Una membresía con `today > end_date` **jamás** puede reportarse como `ACTIVE` ni autorizar acceso normal, aun si un job batch no hubiera actualizado el campo en BD (el estado se evalúa dinámicamente en consulta/servicio además de sincronizarse).
- **RN-MEM-03 (Renovación anticipada):**
  - Si el cliente tiene una membresía vigente (`today <= current.end_date`) y renueva antes del vencimiento, la nueva membresía inicia el día siguiente al vencimiento actual: `new_start_date = current.end_date + 1 día`. El registro anterior permanece intacto.
- **RN-MEM-04 (Renovación después del vencimiento):**
  - Si la membresía anterior ya venció (`today > current.end_date`), la nueva membresía inicia en la fecha actual (`new_start_date = today`, salvo que el usuario especifique explícitamente otra fecha permitida). Los días vencidos no se cobran ni se descuentan retroactivamente salvo acuerdo manual.
- **RN-MEM-05 (Inmutabilidad histórica):**
  - Al renovar, se inserta una nueva fila en `memberships` (`previous_membership_id` opcional apuntando a la anterior). Nunca se modifican `start_date`, `end_date` ni `price_snapshot` de membresías pasadas.
- **RN-MEM-06 (Una sola membresía activa principal):**
  - Un cliente no puede tener dos membresías con vigencias solapadas activas simultáneamente (salvo renovación anticipada futura cuyo `start_date` es posterior al `end_date` actual).

---

## 4. Control de Entradas y Salidas (`RN-ATT`)
- **RN-ATT-01 (Validación de acceso):**
  - Solo un cliente `ACTIVE` con membresía efectiva `ACTIVE` o `EXPIRING_SOON` para `today` puede ingresar normalmente (`is_exception = false`).
- **RN-ATT-02 (Prevención de entradas duplicadas):**
  - Un cliente no puede registrar un nuevo `check-in` si tiene un registro de asistencia abierto (`check_out_at IS NULL`) en la misma fecha operativa.
  - Si quedó un `check-in` abierto de un día anterior olvidado por el cliente/recepción, el sistema debe cerrarlo automáticamente como `AUTO_CLOSED` o permitir cerrarlo antes de abrir el nuevo ingreso del día actual (documentado en `audit_logs` o estado de asistencia).
- **RN-ATT-03 (Excepciones manuales):**
  - Cuando un cliente tiene membresía `EXPIRED`, `SUSPENDED`, `CANCELLED` o no tiene membresía, solo puede ingresar si un usuario con permiso `attendance:override` autoriza la excepción ingresando un `override_reason` no vacío (mínimo 5 caracteres). Queda registrado `authorized_by_user_id` y `is_exception = true`.

---

## 5. Pagos y Comprobantes (`RN-PAY`)
- **RN-PAY-01 (Secuencia de comprobantes):**
  - Cada pago completado genera un número de comprobante único, consecutivo y sin saltos editables manualmente (ej. `REC-000001`).
- **RN-PAY-02 (Anulación de pagos):**
  - Un pago no se borra. Solo un `ADMIN` puede anularlo (`status = VOIDED`) indicando `void_reason`.
  - Si el pago estaba vinculado a una membresía creada por ese mismo pago, al anular el pago el sistema debe advertir y cancelar (`CANCELLED`) dicha membresía si no tiene otros pagos válidos asociados.
  - Si el pago ya forma parte de un cierre de caja confirmado (`cash_closing_id IS NOT NULL`), **no se puede anular directamente**; debe registrarse un egreso de ajuste/devolución en el periodo abierto actual para preservar la cuadratura del cierre histórico.
- **RN-PAY-03 (Prevención de pagos duplicados):**
  - Cada petición de registro de pago desde el cliente web debe incluir una `idempotency_key` (UUID v4). Si llega una petición repetida con la misma clave, el servidor devuelve el resultado original sin crear un segundo cobro.
- **RN-PAY-04 (Leyenda no tributaria):**
  - Todo comprobante generado debe incluir la leyenda: *"Comprobante interno de pago — No válido como factura electrónica de venta"*.

---

## 6. Contabilidad Básica y Cierres de Caja (`RN-FIN`)
- **RN-FIN-01 (No duplicidad entre pagos e ingresos):**
  - Los pagos de clientes (`payments`) son la fuente de verdad de los ingresos por servicios/membresías. El módulo financiero (`financial_transactions`) referencia automáticamente el pago mediante `payment_id` (relación 1:1 para pagos `COMPLETED`) en lugar de permitir que el usuario vuelva a digitar el mismo pago como ingreso manual.
- **RN-FIN-02 (Integridad de cierres de caja):**
  - Un cierre de caja (`cash_closings`) agrupa únicamente transacciones `financial_transactions` con `status = ACTIVE` y `cash_closing_id IS NULL` dentro del rango `[period_start, period_end]`.
  - Al confirmar el cierre, todas las transacciones incluidas reciben `cash_closing_id = closing.id` en una transacción atómica SQL.
  - Una vez cerrado, ningún movimiento perteneciente a ese cierre puede ser editado, anulado ni re-incluido en un cierre futuro.
- **RN-FIN-03 (Fórmula de balance):**
  - `Balance = Total Ingresos Activos - Total Egresos Activos` en el periodo consultado.

---

## 7. Rutinas (`RN-RUT`)
- **RN-RUT-01 (Historial de rutinas):**
  - Asignar una nueva rutina a un cliente nunca elimina ni sobrescribe las asignaciones anteriores en `customer_routines`. La asignación previa pasa a `is_active = false` (`end_date = today`) y la nueva queda `is_active = true`.
- **RN-RUT-02 (Edición de plantillas de rutina):**
  - Si una rutina plantilla (`routines`) se edita, debe advertirse si está asignada actualmente o versionarse/aplicarse según la decisión del entrenador sin destruir la fecha de asignación histórica.
