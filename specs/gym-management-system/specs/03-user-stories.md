# 03 — Historias de Usuario (`03-user-stories.md`)

Cada historia de usuario incluye identificador único, prioridad, formato estándar (`Como / quiero / para`), precondiciones, flujo principal, flujos alternativos, excepciones y criterios de aceptación (`Given / When / Then`).

---

## Módulo: Dashboard (`US-DASH`)

### US-DASH-001: Consultar indicadores operativos del gimnasio
- **Prioridad:** Alta (MVP)
- **Descripción:** Como **Administrador** o **Recepcionista**, quiero visualizar los indicadores clave del gimnasio al iniciar sesión, para conocer en tiempo real el estado de clientes, membresías, ingresos y asistencias del día.
- **Precondiciones:** El usuario está autenticado con rol `ADMIN` o `RECEPTIONIST`.
- **Flujo principal:**
  1. El usuario accede a la ruta principal `/dashboard`.
  2. El sistema consulta los KPIs calculados en la zona horaria del gimnasio (`America/Bogota`).
  3. Se muestran tarjetas de: total clientes, membresías activas, próximas a vencer, vencidas, ingresos del día, check-ins del día, últimos 10 pagos y últimos 10 accesos.
- **Flujos alternativos:**
  - Si el usuario es `ADMIN` (Etapa 2), ve además ingresos del mes, egresos del mes y balance neto.
  - El usuario puede cambiar el rango de fechas para recalcular ingresos, egresos y asistencias.
- **Excepciones:**
  - Si falla la consulta al servidor, se muestra un mensaje de error con botón "Reintentar" sin bloquear la navegación lateral.
- **Criterios de aceptación:**
  - **Given** que existen 10 clientes activos, 2 vencidos y 3 pagos hoy por \$300.000,
    **When** el Administrador abre el Dashboard,
    **Then** el sistema muestra exactamente `10` activos, `2` vencidos e ingresos del día `\$300.000` (excluyendo pagos anulados).

---

## Módulo: Clientes (`US-CLI`)

### US-CLI-001: Registrar un nuevo cliente sin duplicados
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero registrar un nuevo cliente con sus datos personales y consentimiento de datos, para habilitar su inscripción y control de acceso.
- **Precondiciones:** Usuario autenticado con permiso `customers:create`.
- **Flujo principal:**
  1. El recepcionista abre "Nuevo Cliente".
  2. Ingresa nombres, apellidos, número de documento, teléfono y opcionalmente correo, fecha de nacimiento, dirección, foto, observaciones y casilla de consentimiento Ley 1581.
  3. El sistema valida formato y unicidad del documento y guarda el cliente con estado `ACTIVE`.
- **Flujos alternativos:**
  - El recepcionista puede marcar "Guardar y asignar membresía" para pasar directo al cobro.
- **Excepciones:**
  - Si el número de documento ya existe, el sistema bloquea el guardado y muestra enlace al cliente existente.
- **Criterios de aceptación:**
  - **Given** que no existe un cliente con documento `10203040`,
    **When** envío el formulario con datos válidos,
    **Then** el sistema crea el cliente con estado `ACTIVE` y retorna código `201`.
  - **Given** que ya existe un cliente con documento `10203040` (incluso inactivo),
    **When** intento registrar otro cliente con `10203040`,
    **Then** el sistema rechaza la operación con error `409 Conflict` y mensaje claro.

### US-CLI-002: Buscar y consultar historial completo del cliente
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero buscar rápidamente a un cliente por nombre, documento o teléfono y ver su historial, para atenderlo en pocos segundos.
- **Precondiciones:** Usuario autenticado con permiso `customers:read`.
- **Flujo principal:**
  1. El recepcionista escribe en la barra de búsqueda global o en el listado de clientes.
  2. El sistema filtra coincidencias por nombre, apellido, documento o teléfono.
  3. Al seleccionar el cliente, muestra pestañas: Resumen/Membresía actual, Historial de membresías, Pagos, Asistencias (y Rutinas en Etapa 2).
- **Flujos alternativos:** Búsqueda por coincidencias parciales insensible a mayúsculas/acentos.
- **Excepciones:** Si no hay resultados, muestra estado vacío con acceso directo a "Crear cliente".
- **Criterios de aceptación:**
  - **Given** que existen clientes registrados,
    **When** escribo los últimos 4 dígitos del documento o parte del apellido,
    **Then** el sistema muestra las coincidencias en menos de 500 ms.

### US-CLI-003: Desactivar cliente (borrado lógico)
- **Prioridad:** Alta (MVP)
- **Descripción:** Como **Administrador**, quiero desactivar un cliente que ya no asiste o solicitó baja, para mantener limpia la operación diaria sin perder su historial financiero.
- **Precondiciones:** Usuario con permiso `customers:deactivate`.
- **Flujo principal:**
  1. El Administrador abre el perfil del cliente y pulsa "Desactivar cliente".
  2. Confirma la acción en el modal.
  3. El sistema marca `status = INACTIVE` y registra la acción en `audit_logs`.
- **Flujos alternativos:** Reactivación posterior por un Administrador.
- **Excepciones:** Un Recepcionista sin permiso no ve la opción o recibe `403 Forbidden`.
- **Criterios de aceptación:**
  - **Given** un cliente con pagos históricos,
    **When** el Administrador lo desactiva,
    **Then** el cliente pasa a `INACTIVE`, no puede hacer check-in, y sus pagos y membresías previas siguen intactos.

---

## Módulo: Membresías (`US-MEM`)

### US-MEM-001: Consultar vencimiento y días restantes de membresía
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero consultar los días restantes de una membresía, para saber cuándo debe renovarse y advertir al cliente.
- **Precondiciones:** El cliente tiene al menos una membresía registrada.
- **Flujo principal:**
  1. El recepcionista consulta el perfil del cliente o la lista de membresías.
  2. El sistema calcula `remaining_days` comparando `end_date` contra `today` en la zona horaria `America/Bogota`.
- **Flujos alternativos:** Filtrar listado por estado `EXPIRING_SOON` o `EXPIRED`.
- **Excepciones:** Ninguna.
- **Criterios de aceptación:**
  - **Given** que hoy es 25 de marzo en `America/Bogota` y una membresía vence el 30 de marzo,
    **When** consulto su información,
    **Then** el sistema muestra `end_date = 2026-03-30`, `remaining_days = 5` y estado `EXPIRING_SOON` (si el umbral configurado es 5).
  - **Given** que hoy es 31 de marzo y la membresía venció el 30 de marzo,
    **When** consulto su información,
    **Then** el sistema muestra estado `EXPIRED` y `remaining_days = 0`, nunca `ACTIVE`.

### US-MEM-002: Asignar o renovar membresía preservando historial
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero asignar o renovar la membresía de un cliente eligiendo un plan, para extender su vigencia sin alterar los registros anteriores.
- **Precondiciones:** Cliente `ACTIVE`, plan activo seleccionado.
- **Flujo principal:**
  1. El recepcionista selecciona el cliente y pulsa "Renovar / Asignar plan".
  2. Elige el plan (ej. Mensualidad 30 días o 1 mes).
  3. El sistema calcula `start_date` según `RN-MEM-03` (si vigente, día siguiente al vencimiento actual) o `RN-MEM-04` (si vencida, hoy) y calcula `end_date`.
  4. Crea una nueva fila en `memberships` y vincula el flujo al registro de pago.
- **Flujos alternativos:** Renovación sin pago inmediato solo si el Administrador habilita pago pendiente (en MVP, el flujo estándar exige pago).
- **Excepciones:** Cliente `INACTIVE` no puede recibir membresía.
- **Criterios de aceptación:**
  - **Given** una membresía activa que vence el 10 de abril,
    **When** el cliente renueva anticipadamente el 5 de abril por 1 mes,
    **Then** la membresía anterior conserva su `end_date = 10 de abril` y se crea una nueva membresía con `start_date = 11 de abril` y `end_date = 11 de mayo`.

---

## Módulo: Asistencia (`US-ATT`)

### US-ATT-001: Registrar entrada (check-in) con validación de membresía
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero registrar la entrada de un cliente verificando automáticamente su membresía, para controlar el acceso al gimnasio.
- **Precondiciones:** Usuario con permiso `attendance:create`.
- **Flujo principal:**
  1. El recepcionista busca al cliente en la pantalla de Recepción/Asistencia.
  2. El sistema muestra un semáforo visual: Verde (`ACTIVE`), Amarillo (`EXPIRING_SOON` con días restantes), Rojo (`EXPIRED` o sin membresía).
  3. Si está vigente y sin entrada abierta hoy, el recepcionista pulsa "Registrar Entrada".
  4. El sistema guarda `check_in_at`, `identification_method = MANUAL`, `is_exception = false`.
- **Flujos alternativos:**
  - Si está vencida, el sistema bloquea el ingreso normal y ofrece botón "Autorizar Excepción" (pide motivo obligatorio) o "Ir a Renovar".
- **Excepciones:**
  - Si el cliente ya tiene una entrada abierta hoy (`check_out_at IS NULL`), el sistema impide duplicar entrada y ofrece "Registrar Salida".
- **Criterios de aceptación:**
  - **Given** un cliente con membresía `EXPIRED`,
    **When** intento registrar entrada normal,
    **Then** el sistema bloquea el registro (`422 Unprocessable Entity`) y exige autorización de excepción con motivo si se desea dejarlo pasar.
  - **Given** un cliente con entrada abierta hoy a las 08:00 sin salida,
    **When** intento registrar otra entrada a las 08:15,
    **Then** el sistema rechaza la entrada duplicada y ofrece registrar salida.

### US-ATT-002: Registrar salida (check-out)
- **Prioridad:** Alta (MVP)
- **Descripción:** Como **Recepcionista**, quiero registrar la hora de salida de un cliente que ingresó previamente, para conocer la ocupación y mantener el historial completo.
- **Precondiciones:** El cliente tiene una asistencia abierta (`check_out_at IS NULL`).
- **Flujo principal:**
  1. En la lista de "Presentes ahora", el recepcionista pulsa "Salida" junto al cliente.
  2. El sistema registra `check_out_at = NOW()`.
- **Criterios de aceptación:**
  - **Given** una asistencia con `check_out_at = NULL`,
    **When** registro la salida,
    **Then** `check_out_at` queda guardado y el cliente sale de la lista de "Presentes ahora".

---

## Módulo: Pagos e Impresión (`US-PAY`, `US-PRT`)

### US-PAY-001: Registrar pago y generar comprobante único
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Recepcionista**, quiero registrar el pago de un cliente por su membresía o concepto adicional, para dejar constancia financiera y emitir su comprobante.
- **Precondiciones:** Cliente existente, monto > 0, método de pago válido.
- **Flujo principal:**
  1. El recepcionista completa cliente, concepto, monto, método (`CASH`, `TRANSFER`, `OTHER`) y observaciones opcionales.
  2. El frontend genera una `idempotency_key` única para esa operación.
  3. El backend valida, crea el pago, genera el número secuencial `REC-XXXXXX` en `payment_receipts` y (en Etapa 2) crea el ingreso en `financial_transactions`.
- **Flujos alternativos:** Pago combinado con renovación de membresía en una sola transacción atómica.
- **Excepciones:**
  - Doble clic o reintento de red con la misma `idempotency_key` no duplica el cobro.
- **Criterios de aceptación:**
  - **Given** una petición de pago con `idempotency_key = K1`,
    **When** se envía dos veces seguidas por error de red/doble clic,
    **Then** se crea exactamente 1 pago, 1 comprobante y ambas respuestas devuelven ese mismo comprobante.

### US-PAY-002: Anular un pago de forma auditable
- **Prioridad:** Crítica (MVP)
- **Descripción:** Como **Administrador**, quiero anular un pago registrado por error ingresando un motivo, para corregir la información sin borrar el rastro histórico.
- **Precondiciones:** Usuario con rol `ADMIN`, pago en estado `COMPLETED` y no incluido en un cierre de caja confirmado.
- **Flujo principal:**
  1. El Administrador selecciona el pago y pulsa "Anular pago".
  2. Ingresa el motivo obligatorio y confirma.
  3. El sistema marca `status = VOIDED`, guarda `void_reason`, `voided_by`, `voided_at` y registra en `audit_logs`.
- **Excepciones:**
  - Si el pago ya pertenece a un `cash_closing` confirmado, el sistema rechaza la anulación directa y sugiere registrar un egreso de ajuste.
- **Criterios de aceptación:**
  - **Given** un pago `COMPLETED` sin cierre de caja,
    **When** el Administrador lo anula con motivo "Error de digitación",
    **Then** el pago pasa a `VOIDED`, deja de sumar en ingresos del día y queda registrado en `audit_logs`.

### US-PRT-001: Imprimir comprobante en impresora térmica (58 mm / 80 mm)
- **Prioridad:** Alta (MVP, condicionado a validación de hardware)
- **Descripción:** Como **Recepcionista**, quiero imprimir el comprobante de pago en la impresora térmica del gimnasio, para entregar soporte físico al cliente.
- **Precondiciones:** Pago registrado con comprobante generado.
- **Flujo principal:**
  1. Tras confirmar el pago (o desde el historial), el recepcionista pulsa "Imprimir comprobante".
  2. El sistema envía el ticket formateado al adaptador configurado (`58mm` u `80mm`).
  3. Se imprime el ticket con nombre del gimnasio, ID comprobante, fecha/hora, cliente, concepto, valor, método y leyenda no tributaria.
- **Flujos alternativos:** Si no hay impresora térmica configurada o falla, abrir vista de impresión del navegador (`window.print()`) con CSS `@page` de 58mm/80mm.
- **Excepciones:** Error de conexión USB/Red con la impresora muestra alerta sin afectar el pago ya guardado.
- **Criterios de aceptación:**
  - **Given** un pago confirmado y ancho configurado en `80mm`,
    **When** solicito imprimir comprobante,
    **Then** se genera el ticket con todos los campos obligatorios y se registra el intento en `payment_receipts`.

---

## Módulo: Rutinas (`US-RUT`) — Etapa 2

### US-RUT-001: Crear rutina y asignarla a un cliente conservando historial
- **Prioridad:** Alta (Etapa 2)
- **Descripción:** Como **Entrenador**, quiero crear rutinas con ejercicios y asignarlas a mis clientes sin sobrescribir las anteriores, para hacer seguimiento de su evolución.
- **Precondiciones:** Usuario con rol `TRAINER` o `ADMIN`.
- **Flujo principal:**
  1. El entrenador crea/selecciona una rutina con ejercicios (nombre, grupo muscular, series, repeticiones, descanso, observaciones).
  2. La asigna a un cliente con fecha de asignación y observaciones.
  3. El sistema marca la asignación previa como inactiva (`is_active = false`) y crea la nueva como activa.
- **Criterios de aceptación:**
  - **Given** que un cliente ya tiene la rutina "Adaptación" asignada,
    **When** el entrenador le asigna "Hipertrofia",
    **Then** "Hipertrofia" queda como rutina activa y "Adaptación" permanece visible en el historial del cliente.

---

## Módulo: Contabilidad Básica y Cierres de Caja (`US-FIN`, `US-CSH`) — Etapa 2

### US-FIN-001: Registrar egresos e ingresos administrativos
- **Prioridad:** Alta (Etapa 2)
- **Descripción:** Como **Administrador**, quiero registrar egresos (arriendo, servicios, nómina, mantenimiento) e ingresos adicionales, para conocer el balance real del gimnasio.
- **Precondiciones:** Usuario con rol `ADMIN`.
- **Flujo principal:**
  1. El Administrador selecciona "Nuevo movimiento", elige tipo (`EXPENSE` o `INCOME`), categoría, concepto, valor, fecha y método de pago.
  2. El sistema guarda el registro en `financial_transactions` y actualiza el balance del periodo.
- **Criterios de aceptación:**
  - **Given** ingresos por \$2.000.000 y un egreso de arriendo por \$800.000 en el mes,
    **When** consulto el balance del mes,
    **Then** el sistema muestra Balance = \$1.200.000.

### US-CSH-001: Realizar cierre de caja sin doble contabilización
- **Prioridad:** Crítica (Etapa 2)
- **Descripción:** Como **Administrador**, quiero ejecutar un cierre de caja diario, semanal o mensual, para cuadrar efectivo y transferencias y bloquear los movimientos ya cerrados.
- **Precondiciones:** Usuario con rol `ADMIN`; existen movimientos abiertos (`cash_closing_id IS NULL`).
- **Flujo principal:**
  1. El Administrador selecciona el periodo de cierre.
  2. El sistema previsualiza: total efectivo, total transferencias, otros métodos, total ingresos, total egresos y saldo neto de movimientos no cerrados.
  3. El Administrador agrega observaciones (y conteo físico opcional) y pulsa "Confirmar cierre".
  4. El sistema crea `cash_closings` y vincula todas las transacciones incluidas en una transacción atómica.
- **Criterios de aceptación:**
  - **Given** 5 movimientos abiertos hoy que suman \$500.000,
    **When** confirmo el cierre de caja,
    **Then** se crea el cierre por \$500.000 y si intento abrir un nuevo cierre para el mismo rango, esos 5 movimientos ya no aparecen disponibles.

---

## Módulo: Reportes y Roles (`US-REP`, `US-ADM`)

### US-REP-001: Exportar reportes administrativos
- **Prioridad:** Media (MVP CSV / Etapa 2 PDF)
- **Descripción:** Como **Administrador**, quiero filtrar y exportar reportes de membresías, pagos, asistencia y balance en CSV o PDF, para respaldar análisis administrativos.
- **Criterios de aceptación:**
  - **Given** un reporte de pagos filtrados por rango de fechas,
    **When** pulso "Exportar CSV",
    **Then** el navegador descarga un archivo `.csv` con codificación UTF-8 y exactamente las filas filtradas.

### US-ADM-001: Gestionar usuarios y permisos por rol
- **Prioridad:** Alta (MVP)
- **Descripción:** Como **Administrador**, quiero crear usuarios y asignarles su rol (`ADMIN`, `RECEPTIONIST`, `TRAINER`), para controlar quién accede a cada función.
- **Criterios de aceptación:**
  - **Given** un usuario autenticado con rol `TRAINER`,
    **When** intenta acceder a `POST /api/v1/payments` o `GET /api/v1/financial-transactions`,
    **Then** el sistema responde `403 Forbidden`.
