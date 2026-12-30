# 18 — Preguntas Abiertas y Decisiones Confirmadas (`18-open-questions.md`)

Este documento registra las decisiones confirmadas con el solicitante y las preguntas menores aún abiertas antes de iniciar la implementación.

---

## 1. Decisiones Confirmadas

| Tema | Decisión confirmada | Impacto en la especificación |
|---|---|---|
| **Impresora térmica** | **Versión general** (orientado a gimnasio de barrio sin marca fija). | Se implementa `BROWSER_PRINT` (`58mm`/`80mm` configurable) como estándar universal en el MVP y adaptadores `ESCPOS` opcionales en `gym_settings` (`06-architecture.md`). |
| **Topología de despliegue** | **Abierto a ambos escenarios:** servidor local o VPS en la nube. | Docker Compose soporta ambos sin cambios de código (`13-deployment-strategy.md`). |
| **Excepciones en recepción** | **Sí:** el `RECEPTIONIST` puede autorizar excepciones de entrada con motivo obligatorio y trazabilidad. | Confirmado permiso `attendance:override` para `ADMIN` y `RECEPTIONIST` (`10-security-specification.md`). |
| **Modalidades de pago/planes** | Los clientes pagan **día (1 día), semana (7 días) o mes completo (1 mes)**. | Planes semilla configurables en `membership_plans`; ajustada regla `RN-MEM-01` para que `DAYS` sea inclusivo (`end_date = start_date + duration_value - 1`), garantizando que un pase diario venza el mismo día. |
| **Facturación electrónica DIAN y multi-sede** | **Por ahora no.** | Confirmado: una sola sede (`SUP-01`) y sin integración DIAN en MVP/Etapa 2 (`BR-09`). |

---

## 2. Preguntas Menores Pendientes (No bloqueantes para iniciar Fase 0/1)
1. **¿Pueden existir membresías con pago pendiente o abonos parciales, o todo plan (día/semana/mes) se paga 100% al momento del registro?**
   - *Supuesto activo (`SUP-04`):* Pago completo al momento de asignar/renovar.
2. **En planes de mes completo, ¿se mantiene fecha-a-fecha calendario (`15 marzo → 15 abril`) o `30 días` exactos?**
   - *Supuesto activo:* `membership_plans` soporta ambos (`MONTHS` para mes calendario y `DAYS = 30` para 30 días), configurable por el administrador al crear el plan.
