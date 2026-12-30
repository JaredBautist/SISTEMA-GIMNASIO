# 12 — Estrategia de Pruebas (`12-testing-strategy.md`)

## 1. Pirámide y Tipos de Pruebas

| Tipo | Herramienta sugerida | Alcance y objetivo |
|---|---|---|
| **Pruebas Unitarias** | `pytest` (Backend) / `Vitest` (Frontend) | Reglas puras de dominio: cálculo de vencimientos (`DAYS`/`MONTHS`, años bisiestos, fin de mes), días restantes en `America/Bogota`, fórmulas de balance, formateo de ticket `58mm`/`80mm`. |
| **Pruebas de Integración** | `pytest` + PostgreSQL de pruebas (Docker) | Transacciones ACID, restricciones `UNIQUE`/`CHECK`, índices parciales (`uq_attendance_open_customer_day`), rollback ante fallos, `SELECT ... FOR UPDATE` en cierres. |
| **Pruebas de API** | `pytest` + `httpx.AsyncClient` (FastAPI TestClient) | Contratos JSON, códigos HTTP (`200/201/401/403/409/422`), paginación, filtros y envelope de error. |
| **Pruebas de Permisos (RBAC)** | `pytest` parametrizado (Rol × Endpoint) | Verificar que `RECEPTIONIST` y `TRAINER` reciban `403 Forbidden` en endpoints restringidos (anular pagos, egresos, cierres, usuarios). |
| **Pruebas de Integridad Financiera** | `pytest` | Verificar que pagos `VOIDED` no sumen, que no exista doble conteo entre `payments` y `financial_transactions`, y que un cierre confirmado bloquee movimientos. |
| **Pruebas de Impresión** | `pytest` con adaptador Mock / Emulador ESC/POS | Verificar bytes/comandos generados para `58mm` y `80mm`, manejo de impresora desconectada (`print_status = FAILED`) sin revertir el pago. |
| **Pruebas de Concurrencia** | `pytest` + `asyncio.gather` contra PostgreSQL | Dos peticiones simultáneas con misma `idempotency_key`, dos check-ins simultáneos del mismo cliente, y dos cierres de caja concurrentes. |
| **Pruebas de Interfaz / E2E** | `Playwright` | Flujos críticos en navegador desktop (`1280x800`) y móvil (`375x812`): login, crear cliente + membresía + pago, check-in, excepción, anulación. |

---

## 2. Matriz de Escenarios Límite Obligatorios

| ID | Escenario límite | Comportamiento esperado a verificar |
|---|---|---|
| **EDGE-01** | **Renovación antes del vencimiento** | Membresía vigente hasta `2026-04-10`. Se renueva el `2026-04-05` por 1 mes. Nueva membresía inicia `2026-04-11` y vence `2026-05-11`; la anterior queda intacta. |
| **EDGE-02** | **Renovación después del vencimiento** | Membresía venció `2026-03-20`. Se renueva el `2026-03-30`. Nueva membresía inicia `2026-03-30`, sin modificar ni borrar la vencida. |
| **EDGE-03** | **Pago duplicado (doble clic / reintento)** | Dos `POST /payments` con la misma `idempotency_key` crean exactamente 1 fila en `payments` y 1 en `payment_receipts`. |
| **EDGE-04** | **Cliente con membresía vencida** | `POST /attendance/check-in` sin `is_exception=true` retorna `422`. Con `is_exception=true` y `override_reason` válido, permite ingreso y audita `authorized_by`. |
| **EDGE-05** | **Entrada sin salida previa** | Cliente con `check_out_at IS NULL` hoy recibe `409 Conflict` al intentar segundo `check-in` hoy. |
| **EDGE-06** | **Cierre de caja y no doble conteo** | Al confirmar cierre, transacciones reciben `cash_closing_id`. Un segundo cierre sobre el mismo periodo no incluye esas transacciones (total = 0 o error de "sin movimientos"). |
| **EDGE-07** | **Anulación de un pago** | Pago `COMPLETED` fuera de cierre pasa a `VOIDED`, registra `audit_logs`, cancela membresía asociada si aplica; si ya está en cierre confirmado, retorna `422`. |
| **EDGE-08** | **Error durante una transacción** | Si falla la generación del comprobante o `financial_transaction` dentro de `UC-01`, toda la transacción SQL hace `ROLLBACK` (no queda membresía huérfana sin pago). |
| **EDGE-09** | **Pérdida de conexión (Red / Impresora)** | Si falla la impresora térmica tras confirmar pago, el pago se conserva y el comprobante queda disponible para reimpresión/navegador. Si falla la red en frontend, el botón se rehabilita y conserva la misma `idempotency_key` para reintento seguro. |
| **EDGE-10** | **Cambio de día en zona horaria `America/Bogota`** | A las `23:30` UTC-5 (`04:30` UTC del día siguiente), `today` sigue siendo el día local de Colombia; una membresía que vence hoy sigue `ACTIVE` hasta las `23:59:59` local. |
