# 04 — Casos de Uso Detallados (`04-use-cases.md`)

Este documento detalla los flujos críticos de extremo a extremo entre actores, UI, backend y base de datos.

---

## UC-01: Alta rápida de cliente + asignación de primera membresía + pago + recibo
- **Actor primario:** Recepcionista
- **Precondiciones:** Sesión activa con permisos `customers:create`, `memberships:create`, `payments:create`.
- **Flujo principal:**
  1. En `/customers/new`, el recepcionista ingresa datos del cliente y marca consentimiento de datos personales.
  2. Selecciona opción "Guardar y cobrar membresía".
  3. El sistema valida documento único y crea `customers` (`status=ACTIVE`).
  4. En el mismo flujo (o paso 2 del asistente), el recepcionista selecciona un `membership_plan` y fecha de inicio (por defecto `today`).
  5. El sistema muestra la fecha de vencimiento calculada y el precio sugerido.
  6. El recepcionista confirma el método de pago (`CASH` / `TRANSFER` / `OTHER`) y pulsa "Registrar Pago".
  7. En una **única transacción de base de datos**, el backend:
     - Inserta `memberships`.
     - Inserta `payments` (`status=COMPLETED`, validando `idempotency_key`).
     - Genera número consecutivo e inserta `payment_receipts`.
     - Inserta `financial_transactions` vinculado (`payment_id`) cuando el módulo financiero esté activo (Etapa 2).
     - Registra evento en `audit_logs`.
  8. La UI muestra el resumen del comprobante con botón "Imprimir ticket".
- **Postcondición:** Cliente activo, membresía activa, pago registrado y comprobante disponible.

---

## UC-02: Control de acceso en recepción (Check-in y Excepción Manual)
- **Actor primario:** Recepcionista
- **Precondiciones:** Sesión activa con permiso `attendance:create`.
- **Flujo principal:**
  1. El recepcionista busca al cliente por documento, nombre o teléfono en la barra de acceso rápido (`/attendance` o buscador superior).
  2. El sistema retorna estado del cliente, foto (si tiene), plan actual, `end_date`, `remaining_days` y si tiene entrada abierta hoy.
  3. **Caso A (Membresía `ACTIVE` o `EXPIRING_SOON` y sin entrada abierta):**
     - El botón primario "Registrar Entrada" está habilitado.
     - Al pulsarlo, el backend valida nuevamente la vigencia en el servidor e inserta `attendance_records` (`check_in_at=NOW()`, `is_exception=false`, `identification_method=MANUAL`).
  4. **Caso B (Membresía `EXPIRED`, `SUSPENDED`, `CANCELLED` o sin membresía):**
     - La UI muestra alerta roja con el motivo exacto (ej. "Membresía vencida hace 3 días").
     - Se ofrecen dos acciones: "Renovar membresía" o "Autorizar Excepción" (si el rol tiene `attendance:override`).
     - Si elige excepción, debe escribir motivo obligatorio; el backend guarda `is_exception=true`, `override_reason`, `authorized_by_user_id` y registra en `audit_logs`.
  5. **Caso C (Cliente ya tiene entrada abierta hoy):**
     - La UI deshabilita "Registrar Entrada" y muestra el botón "Registrar Salida" (check-out).

---

## UC-03: Renovación de membresía (Anticipada vs. Vencida)
- **Actor primario:** Recepcionista / Administrador
- **Flujo principal:**
  1. El usuario abre el perfil del cliente y pulsa "Renovar membresía".
  2. El backend evalúa la última membresía del cliente:
     - **Subflujo A (Vigente: `today <= current.end_date`):** Propone `start_date = current.end_date + 1 día`.
     - **Subflujo B (Vencida: `today > current.end_date`):** Propone `start_date = today`.
  3. El usuario elige el plan (puede ser distinto al anterior) y registra el pago asociado.
  4. El backend inserta la **nueva** fila en `memberships` con `previous_membership_id = current.id`, sin modificar la fila anterior.

---

## UC-04: Anulación auditable de un pago
- **Actor primario:** Administrador
- **Precondiciones:** Rol `ADMIN`, pago en estado `COMPLETED`.
- **Flujo principal:**
  1. El Administrador busca el pago en `/payments` y abre su detalle.
  2. Pulsa "Anular pago" e ingresa el motivo obligatorio.
  3. El backend verifica que el pago **no** esté incluido en un cierre de caja confirmado (`cash_closing_id IS NULL` en su `financial_transaction`).
  4. En transacción atómica:
     - Actualiza `payments.status = VOIDED`, `void_reason`, `voided_by`, `voided_at`.
     - Si existe `financial_transaction` asociada, la marca `VOIDED` (o genera contra-movimiento auditable).
     - Si el pago creó una membresía y no tiene otros pagos válidos, cambia esa membresía a `CANCELLED`.
     - Registra el evento en `audit_logs`.

---

## UC-05: Cierre de caja administrativo (Etapa 2)
- **Actor primario:** Administrador
- **Precondiciones:** Rol `ADMIN`.
- **Flujo principal:**
  1. El Administrador entra a `/cash-closings/new` y selecciona el periodo (ej. corte diario de hoy).
  2. El backend consulta todas las `financial_transactions` con `status = ACTIVE` y `cash_closing_id IS NULL` dentro del periodo y devuelve un pre-cierre desglosado:
     - Ingresos en efectivo / transferencia / otros.
     - Egresos en efectivo / transferencia / otros.
     - Saldo neto esperado en caja.
  3. El Administrador ingresa observaciones opcionales y el efectivo físico contado (opcional, para calcular diferencia).
  4. Al confirmar, el backend ejecuta una transacción SQL con bloqueo (`SELECT ... FOR UPDATE`) sobre las filas incluidas, crea `cash_closings` (`status=CONFIRMED`) y actualiza `cash_closing_id` en todas esas transacciones.

---

## UC-06: Asignación de rutina de entrenamiento (Etapa 2)
- **Actor primario:** Entrenador
- **Precondiciones:** Rol `TRAINER` o `ADMIN`; cliente `ACTIVE`.
- **Flujo principal:**
  1. El entrenador accede a `/routines`, selecciona o crea una plantilla de rutina con sus ejercicios.
  2. Pulsa "Asignar a cliente", busca al cliente, agrega observaciones y fecha de asignación.
  3. El backend marca cualquier asignación previa activa del cliente (`is_active = true`) como `is_active = false`, `end_date = today`, e inserta el nuevo registro en `customer_routines` con `is_active = true`.
