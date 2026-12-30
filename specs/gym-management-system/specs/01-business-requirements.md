# 01 — Requisitos de Negocio (`01-business-requirements.md`)

## 1. Actores y partes interesadas
| Actor | Rol en el negocio | Necesidad principal |
|---|---|---|
| **Administrador / Dueño** | Propietario o gerente del gimnasio. | Control total de ingresos, egresos, cierres de caja, tarifas, usuarios y reportes para decidir. |
| **Recepcionista** | Personal de mostrador / atención al cliente. | Buscar clientes rápido, cobrar mensualidades, imprimir recibos y controlar entradas/salidas sin fricción. |
| **Entrenador** | Personal técnico deportivo. | Consultar clientes autorizados, crear rutinas reutilizables y asignarlas manteniendo historial. |
| **Cliente (Actor indirecto)** | Usuario final del gimnasio (no accede al sistema en MVP/Etapa 2). | Recibir comprobante claro de su pago, conocer su fecha de vencimiento y acceder a su rutina asignada. |

---

## 2. Requisitos de negocio (`BR-*`)
| ID | Requisito de negocio | Prioridad | Módulo relacionado |
|---|---|---|---|
| **BR-01** | Digitalizar el padrón de clientes evitando registros duplicados por documento de identidad. | Alta | Clientes |
| **BR-02** | Garantizar el cálculo exacto de vigencias y vencimientos de membresías según la zona horaria del gimnasio (`America/Bogota`). | Crítica | Membresías |
| **BR-03** | Impedir el ingreso no controlado de clientes con membresía vencida, registrando cualquier excepción manual con usuario responsable y motivo. | Crítica | Asistencia |
| **BR-04** | Emitir comprobantes internos de pago compatibles con la impresora térmica del gimnasio (58 mm u 80 mm). | Alta | Pagos / Impresión |
| **BR-05** | Mantener la integridad histórica: las renovaciones, anulaciones y reasignaciones de rutinas nunca sobrescriben el historial previo. | Crítica | Membresías, Pagos, Rutinas |
| **BR-06** | Diferenciar claramente pagos de clientes, ingresos/egresos administrativos y cierres de caja para evitar doble contabilización. | Crítica | Contabilidad / Caja |
| **BR-07** | Operar con control de acceso basado en roles (RBAC) para proteger información financiera y configuraciones críticas. | Alta | Seguridad |
| **BR-08** | Cumplir con la normativa colombiana de protección de datos personales (Ley 1581 de 2012) almacenando solo los datos estrictamente necesarios. | Alta | Seguridad / Clientes |
| **BR-09** | Separar claramente los comprobantes internos de pago de la facturación electrónica tributaria (DIAN), la cual queda fuera del alcance inicial. | Crítica | Pagos |
| **BR-10** | Entregar valor rápido mediante un MVP enfocado en recepción, membresías, pagos y control de acceso antes de construir contabilidad y rutinas. | Alta | Alcance / Roadmap |

---

## 3. Restricciones del proyecto
1. **Presupuesto y escala:** Solución a medida para 1 gimnasio pequeño o mediano (estimado: 100 a 2,000 clientes registrados, 1 a 5 usuarios simultáneos del sistema).
2. **Simplicidad operativa:** Prohibido introducir microservicios, orquestadores (Kubernetes), colas distribuidas o cachés externas (Redis) sin necesidad demostrada.
3. **Facturación electrónica:** El sistema **no** emite facturas electrónicas ante la DIAN ni documentos equivalentes electrónicos POS en esta versión. Todo comprobante emitido debe indicar explícitamente que es un soporte interno de pago / recibo de caja no válido como factura tributaria (salvo futura integración formal con proveedor tecnológico autorizado).
4. **Hardware de impresión:** No se asume compatibilidad universal con todas las impresoras térmicas. La impresión directa ESC/POS queda condicionada a validar marca, modelo, interfaz (USB/Red) y ancho de papel (58 mm / 80 mm) del gimnasio.
5. **Hardware de acceso:** Sin torniquetes, biometría (huella) ni reconocimiento facial en el alcance inicial. El check-in es manual en MVP, con arquitectura preparada para lectura QR en futuras mejoras.

---

## 4. Marco normativo aplicable (Colombia)
- **Ley 1581 de 2012 y Decreto 1377 de 2013 (Protección de Datos Personales / Habeas Data):**
  - Se debe registrar la autorización/consentimiento del cliente para el tratamiento de sus datos personales (ej. campo de aceptación y fecha en ficha de cliente).
  - Minimización de datos: no almacenar datos sensibles innecesarios (historia clínica detallada, datos bancarios completos, etc.).
  - Derecho de supresión/actualización: implementado mediante actualización de datos y desactivación/anonimización controlada sin romper la integridad contable histórica.
- **Normativa tributaria (DIAN):**
  - Los pagos registrados en el sistema son control interno operativo. Si el gimnasio está obligado a facturar electrónicamente, deberá hacerlo por su plataforma autorizada o esperar una fase futura de integración.

---

## 5. Supuestos documentados
| ID | Supuesto | Impacto si cambia |
|---|---|---|
| **SUP-01** | El sistema opera inicialmente para **una sola sede** (single-tenant / single-branch), orientado a gimnasios de barrio pequeños o medianos. | Si hay múltiples sedes en el futuro, se requerirá `branch_id` en clientes, cajas y asistencias. |
| **SUP-02** | La zona horaria operativa por defecto es `America/Bogota` (UTC-5), configurable en `gym_settings`. | Afecta cortes diarios, vencimientos y cierres de caja. |
| **SUP-03** | La moneda base es Peso Colombiano (COP), almacenada en `NUMERIC(12,2)`. | Soporta cualquier moneda si se requiere. |
| **SUP-04** | El despliegue queda abierto para **servidor local (mini-PC en el gimnasio)** o **VPS en la nube** mediante Docker Compose. | En VPS, la impresión térmica usa `BROWSER_PRINT`; en servidor local puede usar `BROWSER_PRINT` o `ESCPOS` directo. |
| **SUP-05** | Los planes base contemplan **pase diario (1 día), semana (7 días) y mes completo (1 mes)**, además de cualquier plan personalizado. | Modelados uniformemente en `membership_plans` (`DAYS` / `MONTHS`). |
