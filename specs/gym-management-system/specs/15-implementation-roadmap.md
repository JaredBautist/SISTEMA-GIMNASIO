# 15 — Plan de Implementación (`15-implementation-roadmap.md`)

Desarrollo incremental en fases secuenciales. Ninguna fase inicia sin que los criterios de finalización de la anterior estén verificados.

---

## Fase 0: Fundación Técnica y Base de Datos
- **Objetivo:** Preparar entorno reproducible, estructura modular, migraciones y salud del sistema.
- **Módulos:** Infraestructura, `gym_settings`, esquema inicial DB.
- **Dependencias:** Ninguna.
- **Tareas:**
  1. Configurar repositorio (`backend/` FastAPI + `frontend/` React/Vite/TS/Tailwind + `docker-compose.yml`).
  2. Configurar PostgreSQL 16, SQLAlchemy 2.x, Alembic y endpoint `/health`.
  3. Crear migración inicial con tablas de seguridad, clientes, membresías, pagos, asistencia y auditoría + script de seed (roles, permisos, `gym_settings`, usuario `ADMIN` inicial).
  4. Configurar linter, formateador y pipeline básico de `pytest`.
- **Riesgos:** Inconsistencias en configuración de zona horaria entre contenedor, PostgreSQL y Python.
- **Entregables:** Entorno Docker levantado, migraciones corriendo, seed funcional.
- **Criterio de finalización:** `docker compose up` saludable, `alembic upgrade head` limpio y `GET /health` responde `200 OK`.

---

## Fase 1: Seguridad, Clientes y Membresías (Core MVP)
- **Objetivo:** Autenticación RBAC y gestión completa de clientes y vigencias.
- **Módulos:** `auth`, `users`, `customers`, `membership_plans`, `memberships`.
- **Dependencias:** Fase 0.
- **Tareas:**
  1. Implementar login/refresh/logout JWT, hashing Argon2id y decorador `require_permission`.
  2. Implementar CRUD de clientes con unicidad de documento, búsqueda rápida y desactivación lógica.
  3. Implementar CRUD de planes y servicio de membresías (`DAYS`/`MONTHS`, `America/Bogota`, renovación anticipada y vencida, historial inmutable).
  4. Construir pantallas Frontend: Login, Layout lateral por rol, Clientes (lista + ficha + historial), Planes y Membresías.
- **Riesgos:** Errores en cálculo de fin de mes (ej. 31 de enero + 1 mes) o desfase horario UTC vs `America/Bogota`.
- **Entregables:** Módulos funcionales con pruebas unitarias de fechas y RBAC pasando.
- **Criterio de finalización:** 100% de pruebas unitarias de `RN-MEM-*` y RBAC en verde.

---

## Fase 2: Pagos, Comprobantes, Asistencia y Dashboard (Cierre MVP)
- **Objetivo:** Completar el ciclo diario de recepción y liberar el MVP usable en el gimnasio.
- **Módulos:** `payments`, `payment_receipts`, `printer_adapter`, `attendance`, `dashboard`, `reports` (CSV MVP).
- **Dependencias:** Fase 1 y confirmación del modelo de impresora térmica.
- **Tareas:**
  1. Implementar registro de pagos con `idempotency_key`, consecutivo `REC-XXXXXX`, anulación auditable y flujo atómico con asignación/renovación de membresía.
  2. Implementar adaptador de impresión (`BROWSER_PRINT` obligatorio + `ESCPOS` según hardware validado).
  3. Implementar Check-in / Check-out con validación de membresía, bloqueo de vencidos, excepción manual auditada y prevención de doble entrada.
  4. Implementar Dashboard operativo y exportación CSV básica.
  5. Ejecutar pruebas de integración, concurrencia y E2E (Playwright) de los escenarios `EDGE-01` a `EDGE-10`.
- **Riesgos:** Bloqueo por hardware de impresora no confirmado (mitigado con `BROWSER_PRINT`).
- **Entregables:** **MVP completo listo para producción.**
- **Criterio de finalización:** Todos los casos `US-*` del MVP verificados y backups automáticos probados.

---

## Fase 3: Rutinas, Contabilidad Básica y Cierres de Caja (Etapa 2)
- **Objetivo:** Habilitar operación de entrenadores y control financiero completo del administrador.
- **Módulos:** `routines`, `exercises`, `finance`, `cash_closings`, `reports` (PDF + frecuencia).
- **Dependencias:** Fase 2 (MVP estable).
- **Tareas:**
  1. Implementar catálogo de ejercicios, plantillas de rutinas y asignación histórica a clientes + UI para `TRAINER`.
  2. Implementar categorías financieras, vinculación automática 1:1 con `payments`, registro de egresos e ingresos adicionales.
  3. Implementar pre-cierre y confirmación atómica (`FOR UPDATE`) de `cash_closings`.
  4. Ampliar Dashboard con egresos/balance mensual y reportes PDF.
- **Riesgos:** Descuadres si se permite anular pagos ya cerrados (mitigado con `RN-PAY-02` y `RN-FIN-02`).
- **Entregables:** Sistema completo Etapa 2.
- **Criterio de finalización:** Pruebas de integridad financiera y cierres concurrentes en verde.

---

## Fase 4: Futuras Mejoras (Post-Etapa 2)
- **Objetivo:** Evolucionar según demanda real del gimnasio (QR en recepción, recordatorios WhatsApp/Email, pasarela de pagos, DIAN si aplica).
- **Dependencias:** Fase 3 y definición comercial específica de cada integración.
