# 16 — Criterios de Aceptación y Matriz de Trazabilidad (`16-acceptance-criteria.md`)

## 1. Criterios Globales de Aceptación de Entrega
Para aprobar cada etapa (MVP y Etapa 2) se debe cumplir:
1. 100% de los requisitos funcionales (`FR-*`) de la etapa implementados y verificados.
2. 100% de los escenarios límite (`EDGE-01` a `EDGE-10`) cubiertos por pruebas automatizadas en verde.
3. Cero endpoints críticos sin validación RBAC en backend.
4. Cero discrepancias entre historial de pagos, membresías y movimientos financieros/cierres.
5. Flujo completo de recepción (buscar cliente → validar membresía → check-in) operable en <= 3 pasos.

---

## 2. Matriz de Trazabilidad Completa

| Requisito | Historia de Usuario | Módulo | Entidad de Datos | Endpoint API | Prueba | Criterio de Aceptación |
|---|---|---|---|---|---|---|
| **FR-DASH-01..04** | US-DASH-001 | Dashboard | `customers`, `memberships`, `payments`, `attendance_records`, `financial_transactions` | `GET /api/v1/dashboard/summary` | Integración + E2E | KPIs coinciden exactamente con BD en `America/Bogota`; excluye pagos `VOIDED`. |
| **FR-CLI-01..02** | US-CLI-001 | Clientes | `customers` | `POST /api/v1/customers` | API + Integración | Documento duplicado retorna `409 Conflict`; registro válido retorna `201`. |
| **FR-CLI-03..06** | US-CLI-002, US-CLI-003 | Clientes | `customers`, `audit_logs` | `GET /customers`, `GET /customers/{id}/history`, `POST /customers/{id}/deactivate` | API + RBAC | Búsqueda `<300ms`; desactivación pasa a `INACTIVE` preservando historial. |
| **FR-MEM-01..04** | US-MEM-001 | Membresías | `membership_plans`, `memberships`, `gym_settings` | `GET /memberships`, `POST /membership-plans` | Unitaria (`EDGE-10`) | Vencida nunca aparece `ACTIVE`; `remaining_days` exacto en `America/Bogota`. |
| **FR-MEM-05..07** | US-MEM-002 | Membresías | `memberships` | `POST /memberships/assign`, `POST /memberships/{id}/suspend` | Unitaria + Integración (`EDGE-01`, `EDGE-02`) | Renovación crea nueva fila; anticipada inicia `end_date+1`; vencida inicia `today`. |
| **FR-ATT-01..03** | US-ATT-001 | Asistencia | `attendance_records`, `memberships` | `POST /attendance/check-in` | API + Integración (`EDGE-04`) | Bloquea vencidos con `422` si no hay excepción; registra entrada válida. |
| **FR-ATT-04..07** | US-ATT-001, US-ATT-002 | Asistencia | `attendance_records`, `audit_logs` | `POST /attendance/check-in`, `POST /attendance/{id}/check-out` | Concurrencia + Integración (`EDGE-05`) | Excepción exige motivo y usuario; doble entrada abierta retorna `409`. |
| **FR-PAY-01..03** | US-PAY-001 | Pagos | `payments`, `payment_receipts` | `POST /api/v1/payments` | Concurrencia (`EDGE-03`, `EDGE-08`) | Misma `idempotency_key` no duplica cobro; genera recibo consecutivo único. |
| **FR-PAY-04..05** | US-PAY-002 | Pagos | `payments`, `memberships`, `audit_logs` | `POST /api/v1/payments/{id}/void` | RBAC + Integración (`EDGE-07`) | Solo `ADMIN` anula; requiere motivo; bloqueado si está en cierre confirmado. |
| **FR-PRT-01..03** | US-PRT-001 | Impresión | `payment_receipts`, `gym_settings` | `GET /receipts/{id}`, `POST /receipts/{id}/print` | Unitaria + Mock (`EDGE-09`) | Soporta `58mm`/`80mm`, leyenda no tributaria, fallback navegador si falla hardware. |
| **FR-RUT-01..04** | US-RUT-001 | Rutinas (E2) | `exercises`, `routines`, `routine_exercises`, `customer_routines` | `POST /routines`, `POST /customers/{id}/routines` | Integración + RBAC | Asignar rutina desactiva la anterior (`is_active=false`) sin sobrescribir historial. |
| **FR-FIN-01..04** | US-FIN-001 | Contabilidad (E2) | `financial_categories`, `financial_transactions` | `GET/POST /finance/transactions`, `GET /finance/balance` | Integración financiera | Pago `COMPLETED` vincula 1:1 vía `payment_id`; balance = ingresos - egresos activos. |
| **FR-CSH-01..03** | US-CSH-001 | Cierres (E2) | `cash_closings`, `financial_transactions` | `GET /cash-closings/preview`, `POST /cash-closings` | Concurrencia (`EDGE-06`) | Cierre atómico con `FOR UPDATE`; bloquea movimientos contra doble cierre. |
| **FR-REP-01..02** | US-REP-001 | Reportes | Todas las operativas | `GET /api/v1/reports/{type}` | API + E2E | Exportación CSV (MVP) y PDF (Etapa 2) consistente con filtros aplicados. |
| **FR-ADM-01..03** | US-ADM-001 | Seguridad/Admin | `users`, `roles`, `permissions`, `gym_settings` | `POST /auth/login`, `GET/POST /users`, `PATCH /settings` | RBAC parametrizado | Todos los endpoints protegidos; `TRAINER` y `RECEPTIONIST` reciben `403` fuera de rol. |
