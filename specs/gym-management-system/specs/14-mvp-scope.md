# 14 — Alcance del MVP y División por Etapas (`14-mvp-scope.md`)

Para entregar valor operativo rápido en recepción y evitar sobreingeniería, el sistema se divide estrictamente en **3 etapas**.

---

## 1. MVP — Primera Versión (Operación diaria esencial)
**Objetivo:** Reemplazar cuadernos/Excel en recepción, controlar vencimientos, cobrar mensualidades y validar accesos.

Incluye obligatoriamente:
1. **Autenticación y Roles básicos:** Login JWT, `ADMIN`, `RECEPTIONIST` (y estructura base de `TRAINER`), gestión de usuarios y `gym_settings`.
2. **Gestión de clientes:** Alta, edición, búsqueda rápida, desactivación lógica, prevención de duplicados por documento y consentimiento de datos.
3. **Gestión de planes y membresías:** CRUD de planes, asignación/renovación (anticipada y vencida), cálculo exacto de vencimientos y días restantes (`America/Bogota`), estados (`ACTIVE`, `EXPIRING_SOON`, `EXPIRED`, `SUSPENDED`, `CANCELLED`) e historial inmutable.
4. **Control de asistencia manual:** Check-in con validación de membresía, bloqueo de vencidos, autorización manual de excepciones con motivo, check-out y prevención de doble entrada.
5. **Gestión de pagos:** Registro de cobros (`CASH`, `TRANSFER`, `OTHER`), idempotencia, anulación auditable por `ADMIN` y generación de comprobantes internos secuenciales.
6. **Impresión básica de comprobantes:** Vista térmica `58mm`/`80mm` vía navegador (`BROWSER_PRINT`) + adaptador `ESCPOS` condicionado a validar el hardware real del gimnasio.
7. **Dashboard operativo e Historial:** KPIs del día (clientes, activos, vencidos, próximos a vencer, ingresos del día, check-ins del día, últimos pagos y accesos) y exportación CSV básica.

---

## 2. Segunda Etapa (Gestión deportiva y financiera completa)
**Objetivo:** Completar el control administrativo del dueño y la operación de los entrenadores.

Depende de que el MVP esté estable en producción e incluye:
1. **Gestión de rutinas:** Catálogo de ejercicios, plantillas de rutinas y asignación a clientes con historial (`TRAINER` + `ADMIN`).
2. **Contabilidad administrativa básica:** Categorías de ingresos/egresos, registro de gastos (arriendo, servicios, nómina, mantenimiento, implementos), vinculación automática 1:1 con `payments` (sin duplicidad) y balance por periodo.
3. **Cortes y cierres de caja:** Cierres diarios/semanales/mensuales con desglose por método de pago, bloqueo atómico de movimientos cerrados e historial de cierres.
4. **Reportes ampliados:** Dashboard financiero (ingresos/egresos/balance del mes), frecuencia de visitas y exportación a **PDF** además de CSV.

---

## 3. Futuras Mejoras (Fuera de alcance inicial)
Se contemplan únicamente a nivel de extensibilidad arquitectónica (ADR-03), **no** se implementan en MVP ni Etapa 2:
- Identificación de clientes mediante **código QR** en recepción.
- Notificaciones automáticas (WhatsApp / Email / SMS de recordatorio de vencimiento).
- Integración con pasarelas de pago electrónico (Wompi, PayU, PSE).
- Facturación electrónica tributaria (DIAN) mediante proveedor tecnológico autorizado.
- Aplicación móvil nativa o portal de autogestión para clientes.
- Integración con hardware de acceso (torniquetes, lectores biométricos o reconocimiento facial).

---

## 4. Justificación de la división
- El **MVP** resuelve el 80% del dolor diario del gimnasio (cobros, vencimientos y puerta) con el menor riesgo técnico.
- Separar **Contabilidad y Cierres de Caja** a la Etapa 2 permite validar primero la calidad de los datos de pagos en operación real sin retrasar la salida a producción.
- Dejar **QR, notificaciones y DIAN** en Futuras Mejoras evita dependencias externas costosas y bloqueos regulatorios en la primera entrega.
