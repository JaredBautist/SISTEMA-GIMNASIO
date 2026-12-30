# 02 — Requisitos Funcionales (`02-functional-requirements.md`)

Todos los requisitos funcionales se especifican usando la notación **EARS** (*Easy Approach to Requirements Syntax*: `WHEN / WHILE / IF ... the system SHALL ...`), con identificador único, prioridad y etapa asignada (`MVP`, `Etapa 2`, `Futuro`).

---

## 3.1. Dashboard Administrativo (`FR-DASH`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-DASH-01** | MVP | Alta | WHEN un Administrador o Recepcionista accede al Dashboard, the system SHALL mostrar los indicadores del día y del mes: total de clientes registrados, clientes con membresía activa, membresías próximas a vencer, membresías vencidas, ingresos del día, cantidad de ingresos (check-ins) del día, últimos 10 pagos y últimos 10 accesos. |
| **FR-DASH-02** | Etapa 2 | Alta | WHEN un Administrador consulta el Dashboard financiero extendido, the system SHALL mostrar adicionalmente los ingresos del mes, egresos del mes y el balance financiero neto del periodo seleccionado. |
| **FR-DASH-03** | MVP | Media | WHEN el usuario aplica un filtro de rango de fechas en el Dashboard, the system SHALL recalcular los indicadores basados en periodo (ingresos, egresos, balance, accesos) respetando la zona horaria configurada del gimnasio. |
| **FR-DASH-04** | MVP | Media | WHEN ocurre un nuevo pago, registro de cliente o check-in, the system SHALL permitir actualizar los indicadores mediante recarga automática configurable o botón de actualización manual sin recargar toda la aplicación. |

---

## 3.2. Gestión de Clientes (`FR-CLI`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-CLI-01** | MVP | Crítica | WHEN el usuario registra un cliente con nombres, apellidos, número de documento y teléfono (y opcionalmente correo, fecha de nacimiento, dirección, fotografía, observaciones y consentimiento de datos), the system SHALL validar los datos y asignar un identificador interno único. |
| **FR-CLI-02** | MVP | Crítica | IF el número de documento ingresado ya existe en otro cliente (activo o inactivo), the system SHALL rechazar el registro e informar la coincidencia para evitar duplicados. |
| **FR-CLI-03** | MVP | Crítica | WHEN el usuario ingresa un texto en el buscador de clientes, the system SHALL filtrar en tiempo real o por consulta rápida por nombres, apellidos, número de documento o teléfono. |
| **FR-CLI-04** | MVP | Alta | WHEN el usuario modifica los datos de un cliente existente, the system SHALL validar la unicidad del documento y registrar la modificación en la bitácora de auditoría. |
| **FR-CLI-05** | MVP | Alta | WHEN un usuario autorizado desactiva o elimina lógicamente un cliente, the system SHALL cambiar su estado a `INACTIVE` (sin borrar físicamente sus pagos, membresías ni asistencias históricas). |
| **FR-CLI-06** | MVP | Alta | WHEN el usuario abre el perfil de un cliente, the system SHALL mostrar su ficha e historial completo: membresías, pagos realizados y asistencias (y rutinas asignadas en Etapa 2). |

---

## 3.3. Gestión de Membresías y Mensualidades (`FR-MEM`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-MEM-01** | MVP | Crítica | WHEN el Administrador crea o edita un plan de membresía (`membership_plans`), the system SHALL exigir nombre, tipo de duración (días o meses), valor numérico de duración (> 0) y precio base (>= 0). |
| **FR-MEM-02** | MVP | Crítica | WHEN se asigna una nueva membresía a un cliente con un plan y fecha de inicio, the system SHALL calcular automáticamente la fecha de vencimiento y establecer su estado inicial según la fecha actual del gimnasio. |
| **FR-MEM-03** | MVP | Crítica | WHILE la fecha actual sea posterior a la fecha de vencimiento de una membresía, the system SHALL evaluarla y mostrarla como `EXPIRED` (Vencida), impidiendo que aparezca como `ACTIVE`. |
| **FR-MEM-04** | MVP | Alta | WHILE una membresía esté vigente y falten `<= N` días para su vencimiento (siendo `N` configurable en `gym_settings`, por defecto 5 días), the system SHALL mostrar su estado visual como `EXPIRING_SOON` (Próxima a vencer) y calcular los días restantes exactos. |
| **FR-MEM-05** | MVP | Crítica | WHEN se renueva una membresía, the system SHALL crear un **nuevo registro** de membresía conservando intacto el registro histórico anterior y aplicando las reglas de renovación anticipada o vencida (ver `RN-MEM-03` y `RN-MEM-04`). |
| **FR-MEM-06** | MVP | Media | WHEN un Administrador suspende o cancela una membresía activa, the system SHALL cambiar su estado a `SUSPENDED` o `CANCELLED`, registrar el motivo en auditoría e impedir el acceso normal del cliente. |
| **FR-MEM-07** | MVP | Alta | WHEN el usuario consulta el listado de membresías, the system SHALL permitir filtrar por estado (`ACTIVE`, `EXPIRING_SOON`, `EXPIRED`, `SUSPENDED`, `CANCELLED`) y por rango de vencimiento. |

---

## 3.4. Control de Entradas y Salidas (`FR-ATT`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-ATT-01** | MVP | Crítica | WHEN el recepcionista selecciona un cliente para registrar entrada (check-in), the system SHALL verificar en tiempo real el estado de su membresía vigente. |
| **FR-ATT-02** | MVP | Crítica | IF el cliente tiene membresía `ACTIVE` o `EXPIRING_SOON` y no tiene una entrada abierta sin salida previa, the system SHALL registrar la entrada con fecha/hora exacta y método `MANUAL`. |
| **FR-ATT-03** | MVP | Crítica | IF el cliente tiene membresía `EXPIRED`, `SUSPENDED`, `CANCELLED` o no posee membresía, the system SHALL bloquear el ingreso normal y mostrar una alerta clara del motivo. |
| **FR-ATT-04** | MVP | Alta | IF un ingreso normal es bloqueado por membresía vencida o inexistente, the system SHALL permitir al usuario autorizado (Recepcionista o Administrador, según configuración) autorizar una excepción manual registrando obligatoriamente un motivo y el usuario que la autorizó. |
| **FR-ATT-05** | MVP | Alta | IF el cliente ya tiene un registro de entrada abierto (sin hora de salida) en la jornada actual, the system SHALL impedir registrar una segunda entrada duplicada y ofrecer registrar su salida (`check-out`). |
| **FR-ATT-06** | MVP | Alta | WHEN el recepcionista registra la salida de un cliente con entrada abierta, the system SHALL guardar la hora de salida exacta en el registro correspondiente. |
| **FR-ATT-07** | MVP | Alta | WHEN el usuario consulta el historial de asistencias, the system SHALL permitir filtrar por cliente, rango de fechas y tipo de autorización (normal vs. excepción). |
| **FR-ATT-08** | Futuro | Media | WHEN se habilite el módulo QR en el futuro, the system SHALL reutilizar el mismo servicio de validación de acceso aceptando `identification_method = QR`. |

---

## 3.5. Gestión de Rutinas (`FR-RUT`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-RUT-01** | Etapa 2 | Alta | WHEN un Entrenador o Administrador crea un ejercicio en el catálogo (`exercises`), the system SHALL registrar nombre, grupo muscular y descripción opcional. |
| **FR-RUT-02** | Etapa 2 | Alta | WHEN un Entrenador o Administrador crea o edita una rutina (`routines`), the system SHALL permitir asociar múltiples ejercicios con orden, número de series, repeticiones, tiempo de descanso y observaciones. |
| **FR-RUT-03** | Etapa 2 | Alta | WHEN un Entrenador asigna una rutina a un cliente, the system SHALL crear un nuevo registro en `customer_routines` con fecha de asignación, usuario entrenador, observaciones y estado `ACTIVE`, marcando la asignación anterior (si existía) como `HISTORICAL` sin sobrescribirla. |
| **FR-RUT-04** | Etapa 2 | Media | WHEN se consulta un cliente, the system SHALL mostrar su rutina actual y el historial cronológico de rutinas anteriores. |

---

## 3.6. Gestión de Pagos (`FR-PAY`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-PAY-01** | MVP | Crítica | WHEN el usuario registra un pago asociado a un cliente (y opcionalmente a una membresía o renovación), the system SHALL exigir concepto, valor (> 0), fecha, método de pago (`CASH`, `TRANSFER`, `OTHER`), usuario que registra y número de comprobante único secuencial. |
| **FR-PAY-02** | MVP | Crítica | IF se intenta registrar un pago con el mismo cliente, concepto, monto y ventana de tiempo inmediata (protección contra doble clic / idempotencia), the system SHALL rechazar el duplicado mediante clave de idempotencia. |
| **FR-PAY-03** | MVP | Crítica | WHEN un pago se confirma exitosamente, the system SHALL generar automáticamente el registro de comprobante (`payment_receipts`) con la leyenda de soporte interno no tributario. |
| **FR-PAY-04** | MVP | Crítica | WHEN un Administrador anula un pago, the system SHALL cambiar su estado a `VOIDED`, exigir motivo obligatorio, registrar la acción en `audit_logs` y nunca eliminar el registro físico; si el pago activó una membresía, the system SHALL marcar la acción correspondiente sobre la membresía según regla `RN-PAY-02`. |
| **FR-PAY-05** | MVP | Alta | WHEN el usuario consulta pagos, the system SHALL permitir filtrar por rango de fechas, cliente, método de pago, usuario y estado (`COMPLETED`, `VOIDED`). |

---

## 3.7. Impresión de Comprobantes (`FR-PRT`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-PRT-01** | MVP | Alta | WHEN se genera o consulta un comprobante de pago, the system SHALL renderizar una vista imprimible optimizada para ancho configurable (`58mm` u `80mm`) con: nombre del gimnasio, número de comprobante, fecha y hora, nombre del cliente, concepto, valor, método de pago, datos de membresía (si aplica) y nota de "Comprobante interno - No es factura electrónica". |
| **FR-PRT-02** | MVP | Alta | WHEN el usuario solicita imprimir en impresora térmica, the system SHALL invocar el adaptador configurado en `gym_settings` (ESC/POS por USB/Red o impresión vía controlador del sistema operativo/navegador) y registrar el estado de impresión (`PRINTED` / `FAILED`). |
| **FR-PRT-03** | MVP | Media | IF la impresora térmica no responde o no está conectada, the system SHALL mostrar un mensaje de error claro y permitir descargar/imprimir el comprobante vía diálogo del navegador sin perder el registro del pago. |

---

## 3.8. Contabilidad Administrativa Básica (`FR-FIN`)
| ID | Etapa 2 | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-FIN-01** | Etapa 2 | Alta | WHEN se registra un pago completado de cliente, the system SHALL reflejarlo automáticamente como un movimiento de ingreso vinculado (`payment_id`) sin requerir doble digitación ni duplicar el monto en reportes. |
| **FR-FIN-02** | Etapa 2 | Alta | WHEN un Administrador registra un ingreso adicional o un egreso (arriendo, servicios, mantenimiento, implementos, nómina, otros), the system SHALL exigir tipo (`INCOME`/`EXPENSE`), categoría, concepto, valor (> 0), fecha, método de pago y usuario responsable. |
| **FR-FIN-03** | Etapa 2 | Alta | WHEN se anula un pago vinculado a un movimiento financiero, the system SHALL anular o revertir mediante contra-movimiento auditable el ingreso asociado, manteniendo la consistencia del balance. |
| **FR-FIN-04** | Etapa 2 | Alta | WHEN el Administrador consulta el módulo financiero por un periodo, the system SHALL mostrar totales de ingresos, egresos y balance neto, excluyendo movimientos anulados. |

---

## 3.9. Cortes y Cierres de Caja (`FR-CSH`)
| ID | Etapa 2 | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-CSH-01** | Etapa 2 | Crítica | WHEN el Administrador inicia un cierre de caja para un periodo (diario, semanal o mensual), the system SHALL calcular automáticamente los totales de ingresos en efectivo, ingresos por transferencia, otros ingresos y egresos de los movimientos **no incluidos en cierres confirmados previos**. |
| **FR-CSH-02** | Etapa 2 | Crítica | WHEN el Administrador confirma un cierre de caja (con observaciones opcionales y conteo físico opcional), the system SHALL marcar los movimientos incluidos con `cash_closing_id` e impedir que vuelvan a contabilizarse en otro cierre o que sean editados. |
| **FR-CSH-03** | Etapa 2 | Alta | WHEN se consulta el historial de cierres, the system SHALL mostrar cada cierre con su periodo, totales desglosados, usuario responsable, fecha de confirmación y resumen exportable. |

---

## 3.10. Reportes (`FR-REP`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-REP-01** | MVP | Alta | WHEN el usuario solicita reportes operativos básicos (clientes registrados, activos, membresías vencidas, próximos vencimientos, pagos por periodo, historial de asistencia), the system SHALL generar la vista filtrable y permitir exportar a **CSV**. |
| **FR-REP-02** | Etapa 2 | Alta | WHEN el Administrador solicita reportes ampliados (ingresos por periodo, egresos por periodo, balance, frecuencia de visitas por cliente/horario), the system SHALL generar las vistas consolidadas y permitir exportar a **CSV y PDF**. |

---

## 3.11. Usuarios, Roles y Configuración (`FR-ADM`)
| ID | Etapa | Prioridad | Requisito (EARS) |
|---|---|---|---|
| **FR-ADM-01** | MVP | Crítica | WHEN un usuario intenta acceder al sistema, the system SHALL autenticarlo mediante usuario/correo y contraseña, emitiendo tokens de sesión seguros. |
| **FR-ADM-02** | MVP | Crítica | WHEN un usuario autenticado invoca una operación o pantalla, the system SHALL verificar sus permisos según su rol (`ADMIN`, `RECEPTIONIST`, `TRAINER`) antes de ejecutarla. |
| **FR-ADM-03** | MVP | Alta | WHEN el Administrador actualiza `gym_settings` (nombre del gimnasio, NIT/identificación opcional, dirección, teléfono, zona horaria, días de aviso de vencimiento, ancho de impresora 58/80mm, método de impresión), the system SHALL aplicar los cambios de forma centralizada. |
