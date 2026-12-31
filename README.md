# 🏋️‍♂️ SISTEMA-GIMNASIO

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

> **Sistema integral de gestión y administración de gimnasios** (sede única, desplegable en servidor local o VPS), desarrollado bajo metodología **Spec-Driven Development (SDD)**. Centraliza recepción rápida, clientes, planes y membresías (`America/Bogota`), asistencia, pagos idempotentes, comprobantes térmicos (`58mm`/`80mm`), rutinas, contabilidad básica, cierres de caja atómicos y reportes exportables (**JSON / CSV / PDF**).

---

## 📑 Tabla de Contenidos

- [✨ Características Principales](#-características-principales)
- [🏗️ Arquitectura y Stack Tecnológico](#️-arquitectura-y-stack-tecnológico)
- [📂 Estructura del Repositorio](#-estructura-del-repositorio)
- [🔐 Roles y Permisos (RBAC)](#-roles-y-permisos-rbac)
- [🚀 Puesta en Marcha Rápida](#-puesta-en-marcha-rápida)
  - [Opción 1: Base de datos en Docker + Backend/Frontend local (Desarrollo)](#opción-1-base-de-datos-en-docker--backendfrontend-local-desarrollo)
  - [Opción 2: Docker Compose (Backend + PostgreSQL 16)](#opción-2-docker-compose-backend--postgresql-16)
  - [Notas importantes para Windows (PowerShell)](#notas-importantes-para-windows-powershell)
- [🔑 Credenciales por Defecto](#-credenciales-por-defecto)
- [⚙️ Variables de Entorno](#️-variables-de-entorno)
- [🗺️ Módulos y Rutas del Frontend](#️-módulos-y-rutas-del-frontend)
- [📡 API REST y Documentación](#-api-rest-y-documentación)
- [🧪 Pruebas y Verificación](#-pruebas-y-verificación)
- [💾 Copias de Seguridad (Backups)](#-copias-de-seguridad-backups)
- [🧠 Grafo de Conocimiento (Graphify) y SDD](#-grafo-de-conocimiento-graphify-y-sdd)
- [🚧 Alcance y Exclusiones Explícitas](#-alcance-y-exclusiones-explícitas)
- [✅ Estado del Proyecto](#-estado-del-proyecto)

---

## ✨ Características Principales

### 🟢 MVP — Operación Diaria Esencial
- **🔐 Autenticación y Seguridad:** Contraseñas con **Argon2id**, tokens **JWT** (`access_token` 30 min + `refresh_token` 8 h con rotación y revocación en `/logout`), protección anti fuerza bruta (`429`), **RBAC** granular, bitácora *append-only* (`audit_logs`) y `X-Request-ID`.
- **👥 Gestión de Clientes:** Alta, edición, búsqueda instantánea por nombre/documento/teléfono, código consecutivo `CLI-XXXXXX`, unicidad de documento normalizado (`409 Conflict`), consentimiento de datos (**Ley 1581/2012**), desactivación lógica sin pérdida de historial y ficha con pestañas.
- **💳 Planes y Membresías:** Planes por `DAYS` inclusivos (ej. Pase Diario = 1 día, Semana = 7 días) y `MONTHS` calendario (ej. Mensualidad). Evaluación dinámica en zona horaria **`America/Bogota`**: `ACTIVE`, `EXPIRING_SOON`, `EXPIRED`, `SCHEDULED`, `SUSPENDED`, `CANCELLED`. Renovación anticipada (`end_date + 1`) o vencida (`today`) conservando el historial.
- **🚪 Control de Asistencia Rápido (`<= 3 pasos`):** Buscador global (`Ctrl+K` / `/`), validación automática de membresía, panel en vivo de **Presentes ahora** con salida en 1 clic, prevención de doble entrada (`409`), auto-cierre de entradas olvidadas de días previos y excepciones manuales con motivo obligatorio y auditoría. Preparado para `MANUAL` y futuro `QR`.
- **💰 Pagos e Impresión Térmica:** Registro atómico junto con la membresía, **idempotencia obligatoria** (`idempotency_key`), consecutivo sin saltos `REC-XXXXXX`, anulación auditable por `ADMIN` y vista previa/impresión térmica **`58mm` / `80mm`** (`BROWSER_PRINT` universal + adaptadores `ESCPOS_NETWORK` / `ESCPOS_USB`).
- **📊 Dashboard Operativo:** KPIs en tiempo real (clientes, activos, por vencer, vencidos, ingresos del día, check-ins), últimos pagos y últimas entradas.

### 🔵 Etapa 2 — Gestión Deportiva y Financiera
- **💪 Rutinas y Ejercicios:** Catálogo de ejercicios por grupo muscular, plantillas de rutinas y asignación a clientes preservando historial completo (`is_active = false` en rutinas previas).
- **📒 Contabilidad Básica:** Vinculación automática **1:1** entre pagos de clientes y `financial_transactions` (cero doble digitación ni doble conteo), registro de egresos e ingresos adicionales y balance por periodo.
- **🧮 Cierres de Caja Atómicos:** Previsualización del periodo, desglose por método de pago (`CASH`, `TRANSFER`, `OTHER`), efectivo contado/diferencia y bloqueo concurrente con `SELECT ... FOR UPDATE`.
- **📄 Reportes Exportables:** Exportación en **JSON**, **CSV (UTF-8 BOM)** y **PDF** para clientes, membresías, pagos, asistencia, frecuencia de visitas y finanzas.

---

## 🏗️ Arquitectura y Stack Tecnológico

Monolito modular en capas (`router.py` → `service.py` → `models.py`) + SPA responsiva:

| Capa | Tecnología |
|---|---|
| **Backend** | Python `3.12+` · FastAPI · SQLAlchemy `2.x` · Alembic · Pydantic `v2` · `fpdf2` · `uv` |
| **Base de datos** | PostgreSQL `16` (19 tablas normalizadas) |
| **Seguridad** | Argon2id (`pwdlib`) · JWT (`access` + `refresh` rotativo) · RBAC · `audit_logs` |
| **Frontend** | React `18` · TypeScript `5.7` · Vite `6` · Tailwind CSS `v4` · React Router `7` · `lucide-react` |
| **Infraestructura** | Docker Compose · `pg_dump` backups diarios |
| **Impresión térmica** | `BROWSER_PRINT` (`58mm`/`80mm`) + adaptadores `ESCPOS_NETWORK` / `ESCPOS_USB` |

```text
React SPA (Vite :5173) ──proxy /api──▶ FastAPI (:8000) ──SQLAlchemy──▶ PostgreSQL 16 (:5439 / :5432)
```

---

## 📂 Estructura del Repositorio

```text
SISTEMA-GIMNASIO/
├── .kiro/                      # Paquete ejecutable SDD (requirements.md, design.md, tasks.md)
├── specs/                      # Especificación completa (00-project-overview.md .. 18-open-questions.md)
├── backend/                    # API REST FastAPI + Alembic + Tests + Scripts
│   ├── alembic/                # Migraciones versionadas (0001_initial_schema.py)
│   ├── app/
│   │   ├── core/               # config, security, timezone, errors, audit, pagination
│   │   ├── db/                 # engine, 19 modelos ORM y seed.py idempotente
│   │   └── modules/            # auth, users, settings, customers, memberships,
│   │                           # attendance, payments, routines, finance, reports
│   ├── docs/                   # ARCHITECTURE_AND_API.md
│   ├── scripts/                # backup_db.sh (pg_dump -Fc, retención 30 días)
│   └── tests/                  # Unit, integración, RBAC, EDGE-01..10 y concurrencia
├── frontend/                   # SPA React + TypeScript + Vite + Tailwind CSS v4
│   └── src/
│       ├── components/         # Layout (Sidebar + Ctrl+K), ReceiptModal, UI base
│       ├── lib/                # api.ts (JWT refresh + download), auth.tsx, format.ts
│       └── pages/              # Login, Dashboard, Asistencia, Clientes, Membresías,
│                               # Pagos, Rutinas, Finanzas, Cierres, Reportes, Config
├── graphify-out/               # Grafo de conocimiento (graph.json, graph.html, GRAPH_REPORT.md)
├── docker-compose.yml          # Servicios db (PostgreSQL 16) y backend
└── .env.example                # Plantilla de variables de entorno
```

---

## 🔐 Roles y Permisos (RBAC)

| Módulo / Ruta | `ADMIN` | `RECEPTIONIST` | `TRAINER` |
|---|:---:|:---:|:---:|
| 📊 Dashboard (`/dashboard`) | Completo (incl. finanzas) | Operativo (sin egresos/balance) | ❌ (redirige a `/routines`) |
| 🚪 Asistencia (`/attendance`) | ✅ (incl. excepciones) | ✅ (incl. excepciones) | ❌ |
| 👥 Clientes (`/customers`) | ✅ CRUD + desactivar | ✅ Crear / editar / ver | 👁️ Solo lectura (activos) |
| 💳 Membresías (`/memberships`) | ✅ Planes + suscripciones | ✅ Asignar / renovar | ❌ |
| 💰 Pagos (`/payments`) | ✅ Cobrar + **anular** | ✅ Cobrar / imprimir | ❌ |
| 💪 Rutinas (`/routines`) | ✅ | ❌ | ✅ |
| 📒 Finanzas (`/finance`) | ✅ | ❌ | ❌ |
| 🧮 Cierres de Caja (`/cash-closings`) | ✅ | ❌ | ❌ |
| 📄 Reportes (`/reports`) | ✅ Todos | ⚠️ Operativos (sin finanzas) | ❌ |
| ⚙️ Configuración (`/settings`) | ✅ | ❌ | ❌ |

---

## 🚀 Puesta en Marcha Rápida

### Opción 1: Base de datos en Docker + Backend/Frontend local (Desarrollo)

1. **Clona el repositorio e inicia PostgreSQL 16** (requiere Docker Desktop abierto):
   ```powershell
   git clone https://github.com/JaredBautist/SISTEMA-GIMNASIO.git
   cd SISTEMA-GIMNASIO
   docker compose up -d db
   ```
   > PostgreSQL queda expuesto únicamente en loopback local: `127.0.0.1:5439`.

2. **Configura y levanta el Backend (`http://127.0.0.1:8000`):**
   ```powershell
   cd backend
   uv sync --python 3.12

   # Migraciones y seed idempotente (crea roles, permisos, planes base y admin)
   .\.venv\Scripts\alembic upgrade head
   .\.venv\Scripts\python -m app.db.seed

   # Servidor con recarga en caliente
   .\.venv\Scripts\uvicorn app.main:app --reload --port 8000
   ```
   *(En Linux/macOS usa `uv run alembic upgrade head`, `uv run python -m app.db.seed` y `uv run uvicorn app.main:app --reload --port 8000`.)*

3. **Instala y levanta el Frontend (`http://localhost:5173`):**
   ```powershell
   cd ..\frontend
   npm.cmd install
   npm.cmd run dev
   ```
   > El proxy de Vite redirige automáticamente `/api` y `/health` hacia `http://127.0.0.1:8000`.

---

### Opción 2: Docker Compose (Backend + PostgreSQL 16)

```bash
cp .env.example .env
# ⚠️ En producción cambia POSTGRES_PASSWORD, JWT_SECRET_KEY e INITIAL_ADMIN_PASSWORD
docker compose up -d --build
```

Al iniciar, el contenedor `backend` ejecuta automáticamente `alembic upgrade head` y `python -m app.db.seed`.

---

### Notas importantes para Windows (PowerShell)

- Si PowerShell bloquea `npm` (`npm.ps1`) por política de ejecución, usa **`npm.cmd`**:
  ```powershell
  npm.cmd run dev
  npm.cmd run build
  ```
- Si PowerShell bloquea la activación de `.venv\Scripts\Activate.ps1`, ejecuta los binarios directo (`.\.venv\Scripts\python.exe`, `.\.venv\Scripts\uvicorn.exe`) o usa CMD (`.\.venv\Scripts\activate.bat`).
- *(Opcional)* Para habilitar scripts locales en tu usuario:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```

---

## 🔑 Credenciales por Defecto

El script [`backend/app/db/seed.py`](./backend/app/db/seed.py) crea únicamente la cuenta de administrador inicial:

| Campo | Valor |
|---|---|
| **Usuario** | `admin` *(o correo `admin@gimnasio.local`)* |
| **Contraseña** | `Admin1234!` |

> Los usuarios `RECEPTIONIST` y `TRAINER` se crean desde **Configuración (`/settings`)** una vez inicies sesión como `admin`.

---

## ⚙️ Variables de Entorno

Copia `.env.example` a `.env` (el archivo `.env` real **nunca** se sube a Git):

| Variable | Descripción | Valor ejemplo |
|---|---|---|
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | Credenciales PostgreSQL 16 | `gym_user` / *(cambiar)* / `gym_db` |
| `DB_LOCAL_PORT` | Puerto local de PostgreSQL en host | `5439` |
| `DATABASE_URL` | URI SQLAlchemy + `psycopg` | `postgresql+psycopg://...@db:5432/gym_db` |
| `JWT_SECRET_KEY` | Clave secreta JWT (`openssl rand -hex 32`) | *(cambiar en prod)* |
| `JWT_ACCESS_EXPIRE_MIN` / `JWT_REFRESH_EXPIRE_HOURS` | Expiración de tokens | `30` / `8` |
| `CORS_ORIGINS` | Orígenes permitidos | `http://localhost:5173,http://127.0.0.1:5173` |
| `BACKEND_PORT` | Puerto del backend | `8000` |
| `DEFAULT_TIMEZONE` | Zona horaria operativa | `America/Bogota` |
| `INITIAL_ADMIN_*` | Credenciales iniciales de `seed.py` | `admin` / `Admin1234!` |

---

## 🗺️ Módulos y Rutas del Frontend

| Ruta | Pantalla | Atajo / Detalle |
|---|---|---|
| `/login` | Inicio de sesión | JWT con auto-refresh transparente |
| `/dashboard` | Dashboard | KPIs del día + balance mensual (solo `ADMIN`) |
| `/attendance` | Control de Asistencia | Check-in `<= 3 pasos`, presentes ahora y excepciones |
| `/customers` | Clientes | Búsqueda instantánea y alta rápida |
| `/customers/:id` | Ficha de Cliente | Pestañas: Membresías, Pagos, Asistencias, Rutinas |
| `/memberships` | Membresías y Planes | CRUD de planes + asignación/renovación con cobro atómico |
| `/payments` | Pagos y Comprobantes | Cobros idempotentes, anulación y ticket `58mm`/`80mm` |
| `/routines` | Rutinas y Ejercicios | Ejercicios, plantillas y asignación con historial |
| `/finance` | Finanzas | Ingresos/egresos manuales y balance |
| `/cash-closings` | Cierres de Caja | Preview + confirmación atómica `FOR UPDATE` |
| `/reports` | Reportes | Descarga directa en **CSV** y **PDF** |
| `/settings` | Configuración | Datos del gimnasio, impresora térmica y usuarios |

---

## 📡 API REST y Documentación

- **Healthcheck:** `http://localhost:8000/health`
- **Swagger UI (OpenAPI):** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **Prefijo base:** `/api/v1`
- **Referencia técnica extendida:** [`backend/docs/ARCHITECTURE_AND_API.md`](./backend/docs/ARCHITECTURE_AND_API.md) y [`backend/README.md`](./backend/README.md).

---

## 🧪 Pruebas y Verificación

```bash
# Backend (SQLite en memoria)
cd backend
uv run pytest --cov=app --cov-report=term-missing

# Backend contra PostgreSQL 16 real (incluye concurrencia FOR UPDATE)
TEST_DATABASE_URL="postgresql+psycopg://gym_user:gym_dev_password@127.0.0.1:5439/gym_db" \
  uv run pytest --cov=app --cov-report=term-missing

# Frontend (TypeScript estricto + build de producción)
cd ../frontend
npm.cmd run build
```

---

## 💾 Copias de Seguridad (Backups)

```bash
./backend/scripts/backup_db.sh ./backups
```
Genera un respaldo comprimido `.dump` (`pg_dump -Fc`) con permisos `600` y elimina automáticamente respaldos con más de 30 días.

---

## 🧠 Grafo de Conocimiento (Graphify) y SDD

- **`specs/`**: Documentación completa de negocio, requisitos EARS, historias de usuario, casos de uso, reglas (`RN-*`), arquitectura, diseño ER de 19 tablas, seguridad y riesgos.
- **`.kiro/specs/gym-management-system/`**: Especificación ejecutable (`requirements.md`, `design.md`, `tasks.md`).
- **`graphify-out/`**: Grafo arquitectónico del proyecto (**772 nodos, 2419 aristas, 37 comunidades**):
  - Reporte: [`graphify-out/GRAPH_REPORT.md`](./graphify-out/GRAPH_REPORT.md)
  - Visualización interactiva: `graphify-out/graph.html`
  - Actualizar tras editar código: `graphify update .`

---

## 🚧 Alcance y Exclusiones Explícitas

Para evitar sobreingeniería, **no** forma parte del MVP ni Etapa 2:
- ❌ Facturación electrónica o documento equivalente POS ante la **DIAN** (los comprobantes son soporte interno no tributario).
- ❌ Torniquetes, lectores biométricos (huella/facial) o lectura **QR** activa (la arquitectura ya queda lista para `QR`).
- ❌ Multi-sede, pasarelas de pago en línea, notificaciones automáticas (WhatsApp/SMS/Email) o app móvil para clientes.
- ❌ Microservicios, Kubernetes o Redis.

---

## ✅ Estado del Proyecto

| Área | Tareas SDD | Estado |
|---|---|---|
| 🧱 Fundación y BD (19 tablas + `seed.py` + Docker) | `T-001a`, `T-002`, `T-003` | ✅ Completado |
| 🛡️ Backend MVP (`auth`, `users`, `settings`, `customers`, `memberships`, `payments`, `attendance`, `dashboard`/`reports`, `backup`) | `T-004`–`T-007`, `T-009`–`T-011`, `T-013` | ✅ Completado |
| 📊 Backend Etapa 2 (`routines`, `finance`, `cash_closings`, PDF) | `T-014a`, `T-015`, `T-016a` | ✅ Completado |
| 🖥️ Frontend MVP + Etapa 2 (React + TS + Vite + Tailwind v4) | `T-001b`, `T-008`, `T-012`, `T-014b`, `T-016b` | ✅ Completado (build OK) |
| 🔜 Siguientes pasos sugeridos | Dockerfile Nginx para `frontend` en `docker-compose.yml` + pruebas E2E Playwright | ⏳ Pendiente |

---

<p align="center">
  Desarrollado con enfoque pragmático, atomicidad financiera y <strong>Spec-Driven Development</strong> 🏋️
</p>
