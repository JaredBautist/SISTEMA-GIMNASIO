# 00 — Visión General del Proyecto (`00-project-overview.md`)

## 1. Propósito del documento
Este documento sirve como punto de entrada a la especificación funcional y técnica del **Sistema Integral de Gestión y Administración de Gimnasios** (en adelante, **el Sistema**). Establece el contexto, los objetivos, los principios de diseño, el glosario de dominio y el mapa de navegación de la carpeta `specs/`.

> **Estado de la fase:** Especificación pre-implementación. No existe código de aplicación todavía. Toda decisión de implementación debe respetar los contratos, reglas de negocio y límites de alcance definidos en esta carpeta.

---

## 2. Contexto y problema a resolver
Un gimnasio pequeño o mediano gestiona actualmente sus operaciones críticas (registro de clientes, control de mensualidades, vencimientos, asistencia diaria, cobros, gastos y cierres de caja) de forma manual o mediante hojas de cálculo dispersas. Esto genera:
- Pérdida de ingresos por falta de seguimiento oportuno de membresías vencidas o próximas a vencer.
- Inconsistencias entre pagos recibidos, fechas de vigencia y movimientos de caja.
- Lentitud en recepción durante horas pico al validar si un cliente puede ingresar.
- Ausencia de trazabilidad sobre quién autorizó excepciones, anulaciones o ajustes financieros.
- Falta de visibilidad consolidada del balance operativo (ingresos vs. egresos).

El Sistema centraliza estas operaciones en una **aplicación web responsiva** (computadores de recepción/administración y navegadores móviles), priorizando la **simplicidad operativa**, la **velocidad en recepción** y la **integridad financiera**.

---

## 3. Objetivos principales
| ID | Objetivo | Indicador de éxito esperado |
|---|---|---|
| OBJ-01 | Reducir el trabajo administrativo manual | Registro de cliente, pago o ingreso en menos de 30 segundos desde recepción. |
| OBJ-02 | Evitar inconsistencias en clientes y pagos | Cero membresías vencidas mostradas como activas; cada pago tiene comprobante único y usuario responsable. |
| OBJ-03 | Facilitar el seguimiento de mensualidades | Cálculo automático de vencimientos y lista diaria de próximos vencimientos y vencidos. |
| OBJ-04 | Controlar los accesos al establecimiento | Validación obligatoria de membresía en cada check-in y registro auditable de excepciones. |
| OBJ-05 | Centralizar los movimientos financieros | Trazabilidad única entre pagos de clientes, ingresos/egresos administrativos y cierres de caja sin doble conteo. |
| OBJ-06 | Facilitar la consulta histórica | Historial inmutable de membresías, pagos, asistencias y rutinas por cliente. |
| OBJ-07 | Apoyar la toma de decisiones | Dashboard operativo en tiempo real y reportes exportables (CSV/PDF). |

---

## 4. Principios de desarrollo y arquitectura
1. **Monolito modular sobre complejidad distribuida:** Un único backend modular (FastAPI) y una única base de datos relacional (PostgreSQL). Sin microservicios, Kubernetes ni Redis salvo justificación técnica real futura.
2. **Separación de responsabilidades:** Capas claras (`API/Routers` → `Servicios de Aplicación/Dominio` → `Repositorios/Persistencia`), sin lógica de negocio en controladores ni en el frontend.
3. **Validación en frontera y dominio:** Validación en frontend (UX inmediata) y validación autoritativa en backend (Pydantic + reglas de dominio + restricciones SQL).
4. **Integridad y trazabilidad:** Ningún registro histórico financiero o de membresía se sobrescribe; las anulaciones y correcciones generan trazabilidad en `audit_logs`.
5. **Seguridad desde el diseño:** RBAC estricto, contraseñas con hash seguro, mínimo almacenamiento de datos sensibles (cumplimiento Ley 1581 de 2012 en Colombia).
6. **Extensibilidad pragmática:** El módulo de asistencia se diseña desacoplado del método de identificación (`MANUAL` ahora, `QR` en etapa futura) y la impresión térmica mediante adaptadores intercambiables (`ESC/POS` / controlador SO).

---

## 5. Glosario de dominio
| Término | Definición |
|---|---|
| **Cliente (`Customer`)** | Persona registrada en el gimnasio que adquiere membresías, registra asistencias y puede tener rutinas asignadas. |
| **Plan de membresía (`MembershipPlan`)** | Plantilla configurable de duración (días/meses) y precio base (ej. Mensualidad 30 días, Trimestre 90 días). |
| **Membresía (`Membership`)** | Instancia de suscripción asignada a un cliente con fecha de inicio, fecha de vencimiento calculada y estado operativo. |
| **Check-in / Check-out** | Registro de entrada y salida de un cliente en las instalaciones del gimnasio. |
| **Excepción de acceso** | Autorización manual y auditada para permitir el ingreso de un cliente cuya membresía no está activa. |
| **Pago (`Payment`)** | Transacción económica recibida de un cliente (membresía, inscripción u otro concepto) que genera un comprobante. |
| **Comprobante (`PaymentReceipt`)** | Soporte interno no tributario (no es factura electrónica DIAN) emitido por un pago y apto para impresión térmica. |
| **Movimiento financiero (`FinancialTransaction`)** | Registro de ingreso o egreso administrativo del gimnasio. |
| **Cierre de caja (`CashClosing`)** | Corte administrativo de un periodo que consolida ingresos, egresos y totales por método de pago, bloqueando su doble contabilización. |

---

## 6. Mapa de documentación (`specs/`)
| Archivo | Contenido |
|---|---|
| [01-business-requirements.md](./01-business-requirements.md) | Requisitos de negocio, actores, normativa y supuestos. |
| [02-functional-requirements.md](./02-functional-requirements.md) | Requisitos funcionales (`FR-*`) en formato EARS por módulo. |
| [03-user-stories.md](./03-user-stories.md) | Historias de usuario (`US-*`) con criterios Given/When/Then. |
| [04-use-cases.md](./04-use-cases.md) | Casos de uso detallados (`UC-*`) para flujos críticos. |
| [05-business-rules.md](./05-business-rules.md) | Reglas de negocio (`RN-*`) de fechas, pagos, caja y estados. |
| [06-architecture.md](./06-architecture.md) | Arquitectura lógica, física, stack tecnológico y ADRs. |
| [07-database-design.md](./07-database-design.md) | Modelo relacional normalizado, diagrama ER, índices y restricciones. |
| [08-api-specification.md](./08-api-specification.md) | Contratos REST, DTOs, errores y permisos por endpoint. |
| [09-ui-ux-specification.md](./09-ui-ux-specification.md) | Pantallas, navegación, flujos rápidos de recepción y estados. |
| [10-security-specification.md](./10-security-specification.md) | Autenticación, RBAC, integridad financiera y Ley 1581/2012. |
| [11-non-functional-requirements.md](./11-non-functional-requirements.md) | RNF medibles (rendimiento, disponibilidad, backup, WCAG). |
| [12-testing-strategy.md](./12-testing-strategy.md) | Estrategia de pruebas y escenarios límite obligatorios. |
| [13-deployment-strategy.md](./13-deployment-strategy.md) | Docker Compose, migraciones, backups e impresión térmica. |
| [14-mvp-scope.md](./14-mvp-scope.md) | Alcance dividido en MVP, Etapa 2 y Futuras mejoras. |
| [15-implementation-roadmap.md](./15-implementation-roadmap.md) | Fases incrementales de desarrollo, tareas y criterios de cierre. |
| [16-acceptance-criteria.md](./16-acceptance-criteria.md) | Criterios globales y matriz de trazabilidad completa. |
| [17-risk-analysis.md](./17-risk-analysis.md) | Matriz de riesgos técnicos, operativos y legales. |
| [18-open-questions.md](./18-open-questions.md) | Preguntas pendientes priorizadas y supuestos adoptados. |
