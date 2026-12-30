# 06 — Arquitectura del Sistema (`06-architecture.md`)

## 1. Estilo arquitectónico
Se adopta un **Monolito Modular en Capas** (Backend API REST + SPA Frontend + Base de Datos Relacional), desplegado mediante contenedores Docker.

### Justificación de la simplicidad (Por qué NO microservicios, Kubernetes ni Redis)
- **Volumen operativo real:** Un gimnasio pequeño/mediano tiene entre 1 y 5 usuarios internos concurrentes y cientos de operaciones diarias.
- **Transaccionalidad ACID:** Operaciones como *crear membresía + registrar pago + emitir comprobante + registrar ingreso financiero* requieren atomicidad en una sola transacción SQL, algo trivial en un monolito con PostgreSQL y costoso en microservicios.
- **Costo de mantenimiento:** Un solo repositorio backend y un solo frontend reducen drásticamente el tiempo de despliegue, depuración y respaldo.
- **Sin Redis inicialmente:** Con <10 usuarios concurrentes, PostgreSQL maneja sesiones/refresh tokens y consultas de dashboard en milisegundos con índices adecuados.

---

## 2. Stack tecnológico recomendado y justificación

| Capa | Tecnología | Justificación |
|---|---|---|
| **Backend** | **Python 3.12+ / FastAPI** | Tipado estricto, validación automática con Pydantic v2, alto rendimiento ASGI, documentación OpenAPI nativa y ecosistema maduro para impresión ESC/POS (`python-escpos`) y PDF (`WeasyPrint` / `ReportLab`). |
| **ORM / Migraciones** | **SQLAlchemy 2.x + Alembic** | Control explícito de transacciones, consultas tipadas, migraciones versionadas reproducibles. |
| **Base de datos** | **PostgreSQL 16** (Prod) / **SQLite** (Solo tests unitarios rápidos) | Integridad referencial estricta, `TIMESTAMPTZ`, `NUMERIC(12,2)` exacto para dinero, bloqueos `FOR UPDATE` para cierres de caja e idempotencia. |
| **Frontend** | **React 18+ / TypeScript / Vite / Tailwind CSS** | Interfaz rápida tipo SPA, tipado compartido con contratos de API, diseño responsivo rápido para escritorio en recepción y celulares. |
| **Infraestructura** | **Docker + Docker Compose + Nginx** | Despliegue reproducible en un VPS económico o mini-PC local del gimnasio con backups automatizados. |

---

## 3. Arquitectura lógica del Backend (Módulos)
Cada módulo vive bajo `backend/app/modules/<modulo>/` con separación clara:
- `router.py` (capa HTTP / validación de entrada y permisos)
- `schemas.py` (contratos Pydantic de entrada/salida)
- `service.py` (reglas de negocio puras y orquestación transaccional)
- `models.py` (entidades SQLAlchemy)

```mermaid
flowchart TB
    UI["Frontend SPA (React + TypeScript + Tailwind)"] -->|HTTPS JSON /api/v1| API["FastAPI Gateway & Auth Middleware"]
    subgraph Backend["Monolito Modular FastAPI"]
        API --> M_AUTH["auth & rbac"]
        API --> M_CLI["customers"]
        API --> M_MEM["memberships"]
        API --> M_ATT["attendance"]
        API --> M_PAY["payments & receipts"]
        API --> M_RUT["routines (Etapa 2)"]
        API --> M_FIN["finance & cash_closings (Etapa 2)"]
        API --> M_REP["reports"]
        M_PAY --> PRT["Printer Adapter Port"]
    end
    Backend --> DB[("PostgreSQL 16")]
    PRT -->|ESC/POS USB/Red o Fallback PDF/Browser| HW["Impresora Térmica 58/80mm"]
```

---

## 4. Registros de Decisiones de Arquitectura (ADRs)

### ADR-01: Monolito modular con PostgreSQL único
- **Contexto:** Se requiere estabilidad, integridad financiera y bajo costo operativo.
- **Decisión:** Implementar un monolito modular en FastAPI conectado a una única instancia PostgreSQL.
- **Consecuencias:** Transacciones ACID simples, cero latencia de red entre módulos, fácil respaldo. Si en el futuro se vuelve multi-sede, solo se agrega `gym_id` / `branch_id`.

### ADR-02: Puerto abstracto de impresión térmica (`ReceiptPrinter`)
- **Contexto:** El gimnasio posee una impresora térmica cuya marca, interfaz (USB/Red) y ubicación del servidor (local vs. nube) aún deben confirmarse.
- **Decisión:** Definir una interfaz `ReceiptPrinter` con tres estrategias intercambiables configuradas en `gym_settings`:
  1. `BROWSER_PRINT`: Render HTML/CSS optimizado `@page { size: 80mm auto; }` (funciona siempre, cero drivers en servidor, ideal si el backend corre en la nube).
  2. `ESCPOS_NETWORK`: Envío directo TCP/IP (puerto 9100) desde backend si impresora y servidor comparten LAN.
  3. `ESCPOS_USB`: Envío vía USB/serial si el backend corre localmente en el PC/servidor del gimnasio (o mediante un agente local ligero futuro).
- **Consecuencias:** El MVP no se bloquea por el modelo exacto de impresora y el pago nunca falla si la impresora está desconectada.

### ADR-03: Desacoplamiento del método de identificación en Asistencia (`MANUAL` → `QR`)
- **Contexto:** El MVP usa registro manual en recepción; en el futuro se agregará lectura QR.
- **Decisión:** El servicio `AttendanceService.check_in(customer_id, method, ...)` recibe `identification_method` (`MANUAL` | `QR`) y centraliza toda la lógica de validación de membresía y prevención de duplicados.
- **Consecuencias:** Agregar QR en el futuro solo requiere generar un token/código por cliente y un endpoint/lector que resuelva `qr_token -> customer_id` llamando al mismo servicio.

### ADR-04: Evaluación dinámica + sincronización de estado de membresías
- **Contexto:** Una membresía vencida nunca debe mostrarse como activa aunque un proceso programado no haya corrido a medianoche.
- **Decisión:** El cálculo de `effective_status` (`ACTIVE`, `EXPIRING_SOON`, `EXPIRED`) y `remaining_days` se ejecuta en tiempo real en la capa de servicio usando `today_in_gym_tz()` contra `end_date`. Adicionalmente, el estado persistido puede sincronizarse al consultar o mediante tarea ligera diaria.
- **Consecuencias:** Cero riesgo de falsos positivos de acceso por retrasos de cronjobs.
