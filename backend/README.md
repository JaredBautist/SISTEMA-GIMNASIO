# Backend — Sistema Integral de Gestión y Administración de Gimnasios

Backend modular construido con **Python 3.12+**, **FastAPI**, **SQLAlchemy 2.x**, **Alembic**, **Pydantic v2** y **PostgreSQL 16**, siguiendo estrictamente las especificaciones de [`specs/`](../specs/00-project-overview.md) y [`.kiro/specs/gym-management-system/`](../.kiro/specs/gym-management-system/requirements.md).

---

## 1. Características implementadas
- **Autenticación y Seguridad (`auth`, `users`, `settings`):**
  - Hashing de contraseñas con **Argon2id** (`pwdlib`).
  - Tokens JWT (`access_token` 30 min + `refresh_token` 8 h con rotación y revocación en `/logout`).
  - Rate-limiting anti fuerza bruta en `/api/v1/auth/login` (`429 Too Many Requests`).
  - Control de acceso granular por permisos (**RBAC**: `ADMIN`, `RECEPTIONIST`, `TRAINER`).
  - Bitácora de auditoría *append-only* (`audit_logs`) y trazabilidad `X-Request-ID` en logs JSON estructurados.
- **Clientes (`customers`):**
  - Normalización y unicidad estricta de `document_number` (`409 Conflict`), código interno consecutivo `CLI-XXXXXX`, búsqueda rápida por nombre/documento/teléfono, consentimiento Ley 1581/2012, desactivación lógica (`INACTIVE`) e historial consolidado.
- **Planes y Membresías (`memberships`):**
  - Planes por `DAYS` inclusivos (`Pase Diario` = 1 día vence hoy a las `23:59:59`, `Semana` = 7 días) y `MONTHS` calendario (`Mensualidad` = 1 mes).
  - Evaluación dinámica de estado en zona horaria del gimnasio (`America/Bogota`): `ACTIVE`, `EXPIRING_SOON`, `EXPIRED`, `SCHEDULED`, `SUSPENDED`, `CANCELLED`. Una membresía vencida **nunca** se reporta como `ACTIVE`.
  - Renovación anticipada (`current.end_date + 1 día`) y posvencimiento (`today`) sin sobrescribir registros históricos, con opción de cobro atómico en una sola transacción SQL.
- **Pagos, Comprobantes e Impresión Térmica (`payments`):**
  - Idempotencia obligatoria (`idempotency_key` / header `Idempotency-Key`), consecutivo sin saltos `REC-XXXXXX`, leyenda obligatoria de soporte interno no tributario (no factura electrónica DIAN).
  - Anulación auditable por `ADMIN` (bloqueada si el movimiento ya pertenece a un cierre de caja confirmado).
  - Puerto de impresión térmica `58mm`/`80mm`: `BROWSER_PRINT` (HTML `@page` universal para VPS o local), `ESCPOS_NETWORK` (TCP/IP) y `ESCPOS_USB` con fallback seguro sin perder el pago.
- **Control de Asistencia (`attendance`):**
  - Check-in con validación de membresía en tiempo real, auto-cierre de entradas olvidadas de días previos, bloqueo de doble entrada abierta el mismo día (`409`) y excepciones manuales con motivo obligatorio y auditoría. Preparado para `MANUAL` y `QR`.
- **Rutinas (`routines` — Etapa 2):**
  - Catálogo de ejercicios, plantillas de rutinas y asignación a clientes preservando el historial (`is_active = false` en rutinas previas).
- **Contabilidad Básica y Cierres de Caja (`finance` — Etapa 2):**
  - Vinculación automática 1:1 entre pagos de clientes y `financial_transactions` (`payment_id`) evitando doble digitación y doble conteo.
  - Registro de egresos e ingresos adicionales, consulta de balance y cierres de caja atómicos con bloqueo `SELECT ... FOR UPDATE`.
- **Dashboard y Reportes (`reports`):**
  - KPIs operativos y financieros en `/api/v1/dashboard/summary` (con enmascaramiento financiero automático para `RECEPTIONIST`) y exportación en **JSON**, **CSV (UTF-8 BOM)** y **PDF**.

---

## 2. Estructura del directorio `backend/`

```text
backend/
├── alembic/                    # Migraciones versionadas de base de datos
│   ├── env.py
│   └── versions/
│       └── 0001_initial_schema.py
├── app/
│   ├── core/                   # Configuración, zona horaria, errores, JWT/Argon2, auditoría, paginación
│   ├── db/                     # Motor SQLAlchemy 2.x, 19 modelos relacionales y seed idempotente
│   ├── modules/
│   │   ├── auth/               # Login, refresh, logout, dependencias RBAC
│   │   ├── users/              # Gestión de usuarios y roles
│   │   ├── settings/           # Configuración singleton del gimnasio e impresora
│   │   ├── customers/          # Clientes e historial completo
│   │   ├── memberships/        # Planes, membresías, vigencias y renovaciones
│   │   ├── attendance/         # Check-in, check-out y excepciones
│   │   ├── payments/           # Pagos idempotentes, recibos y adaptadores térmicos
│   │   ├── routines/           # Ejercicios, rutinas e historial por cliente
│   │   ├── finance/            # Ingresos/egresos, balance y cierres de caja
│   │   └── reports/            # Dashboard summary y exportación JSON/CSV/PDF
│   └── main.py                 # App FastAPI, middlewares y healthcheck
├── docs/
│   └── ARCHITECTURE_AND_API.md # Referencia técnica detallada y catálogo de endpoints
├── scripts/
│   └── backup_db.sh            # Respaldo automático pg_dump con retención de 30 días
├── tests/                      # Suite unitaria, integración, RBAC, EDGE-01..10 y concurrencia Postgres
├── Dockerfile
├── alembic.ini
└── pyproject.toml
```

---

## 3. Ejecución con Docker Compose (Local o VPS)

Desde la raíz del repositorio:

```bash
cp .env.example .env
# Editar JWT_SECRET_KEY, POSTGRES_PASSWORD e INITIAL_ADMIN_PASSWORD en producción
docker compose up -d --build
```

- **Healthcheck:** `http://localhost:8000/health`
- **Documentación interactiva OpenAPI (Swagger):** `http://localhost:8000/docs`
- Al iniciar el contenedor `backend`, se ejecutan automáticamente `alembic upgrade head` y `python -m app.db.seed` (idempotente).

---

## 4. Desarrollo local con `uv`

```bash
# 1. Levantar únicamente PostgreSQL 16 en Docker (expuesto en 127.0.0.1:5439)
docker compose up -d db

# 2. Instalar dependencias en entorno virtual Python 3.12
cd backend
uv sync --python 3.12

# 3. Ejecutar migraciones y datos semilla
export DATABASE_URL="postgresql+psycopg://gym_user:gym_dev_password@127.0.0.1:5439/gym_db"
uv run alembic upgrade head
uv run python -m app.db.seed

# 4. Iniciar servidor en modo recarga
uv run uvicorn app.main:app --reload --port 8000
```

---

## 5. Ejecución de Pruebas y Cobertura

```bash
cd backend

# Suite rápida (SQLite en memoria)
uv run pytest --cov=app --cov-report=term-missing

# Suite completa contra PostgreSQL 16 real (incluye pruebas de concurrencia FOR UPDATE)
TEST_DATABASE_URL="postgresql+psycopg://gym_user:gym_dev_password@127.0.0.1:5439/gym_db" \
  uv run pytest --cov=app --cov-report=term-missing
```

---

## 6. Copias de Seguridad (Backups)

```bash
./backend/scripts/backup_db.sh ./backups
```
Genera un archivo comprimido `.dump` (`pg_dump -Fc`) con permisos `600` y limpia respaldos con más de 30 días.

Para más detalles de arquitectura, contratos JSON y reglas de negocio implementadas, consulte [`docs/ARCHITECTURE_AND_API.md`](./docs/ARCHITECTURE_AND_API.md).
