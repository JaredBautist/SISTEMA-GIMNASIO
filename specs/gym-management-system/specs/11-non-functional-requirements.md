# 11 — Requisitos No Funcionales (`11-non-functional-requirements.md`)

Todos los requisitos no funcionales están redactados de forma verificable y proporcional a un gimnasio pequeño/mediano.

| ID | Categoría | Requisito medible | Criterio de verificación |
|---|---|---|---|
| **NFR-PERF-01** | Rendimiento | La búsqueda de clientes y consulta de estado de membresía debe responder en **<= 300 ms** (p95) con hasta 10,000 registros en PostgreSQL. | Prueba de carga/latencia sobre `/api/v1/customers?q=...` con datos semilla. |
| **NFR-PERF-02** | Rendimiento | El registro de check-in, pago o renovación debe completarse en **<= 500 ms** (p95), excluyendo el tiempo físico de respuesta de la impresora térmica. | Medición de tiempos de respuesta API en pruebas de integración. |
| **NFR-PERF-03** | Rendimiento | El Dashboard debe cargar todos sus indicadores en **<= 1.0 s** (p95). | Consultas SQL agregadas indexadas y medidas en endpoint `/dashboard/summary`. |
| **NFR-AVAIL-01** | Disponibilidad | El sistema debe soportar operación continua durante el horario del gimnasio (típicamente 05:00 a 22:00, 7 días/semana) con reinicio automático de contenedores ante fallos (`restart: unless-stopped`). | Configuración Docker Compose + endpoint `/health` monitoreado. |
| **NFR-SCALE-01** | Escalabilidad | Soportar sin degradación al menos **5,000 clientes**, **50,000 registros de asistencia** y **10 usuarios concurrentes**. | Índices definidos en `07-database-design.md`. |
| **NFR-MAINT-01** | Mantenibilidad | Cobertura de pruebas automatizadas **>= 80%** en la lógica crítica de dominio (membresías, vencimientos, pagos, asistencia y cierres de caja). | Reporte `pytest --cov`. |
| **NFR-MAINT-02** | Mantenibilidad | Migraciones de base de datos 100% versionadas con Alembic (cero cambios manuales en producción). | Verificación de `alembic upgrade head` en CI/despliegue. |
| **NFR-USAB-01** | Usabilidad | El flujo de check-in en recepción debe completarse en **<= 3 clics/pasos** desde el buscador rápido. | Prueba de flujo UI en `/attendance`. |
| **NFR-A11Y-01** | Accesibilidad | Cumplir lineamientos básicos **WCAG 2.1 AA**: contraste mínimo 4.5:1 en textos y badges de estado, navegación por teclado (`Tab`/`Enter`) en formularios y etiquetas `label` asociadas a cada input. | Auditoría manual/automatizada (Lighthouse/Axe) en pantallas principales. |
| **NFR-COMP-01** | Compatibilidad | Funcionar correctamente en las últimas 2 versiones de Chrome, Edge, Firefox y Safari móvil/desktop (resoluciones desde `360px` hasta `1920px`). | Pruebas E2E en viewport desktop y móvil. |
| **NFR-COMP-02** | Compatibilidad | Soportar comprobantes configurables para ancho térmico **58 mm** y **80 mm**. | Validación visual/impresión en ambos formatos. |
| **NFR-REC-01** | Recuperación | Copias de seguridad automáticas diarias de PostgreSQL con retención mínima de **30 días**; **RPO <= 24 horas** y **RTO <= 2 horas**. | Simulacro de restauración de `pg_dump` en entorno limpio. |
| **NFR-OBS-01** | Observabilidad | Logs estructurados en formato JSON (nivel, timestamp, `request_id`, `user_id`, ruta, duración, código HTTP) y rotación automática de logs. | Inspección de salida estándar de contenedores Docker. |
