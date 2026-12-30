# SISTEMA-GIMNASIO

Sistema integral de gestión y administración de gimnasios desarrollado bajo **Spec-Driven Development (SDD)**.

## Estructura del Repositorio

- **`specs/`** — Especificación funcional y técnica exhaustiva (requisitos de negocio, EARS funcionales, historias de usuario, casos de uso, reglas de negocio, arquitectura, modelo ER de 19 tablas, contratos API, UI/UX, seguridad, RNF, estrategia de pruebas, despliegue, MVP, roadmap, trazabilidad y análisis de riesgos).
- **`.kiro/`** — Paquete ejecutable SDD (`requirements.md`, `design.md`, `tasks.md`).
- **`backend/`** — Monolito modular en **Python 3.12 + FastAPI + SQLAlchemy 2.x + Alembic + PostgreSQL 16** con autenticación Argon2id/JWT, RBAC (`ADMIN`, `RECEPTIONIST`, `TRAINER`), clientes, planes/membresías (`America/Bogota`), asistencia, pagos idempotentes, impresión térmica híbrida (`58mm`/`80mm`), rutinas, contabilidad básica, cierres de caja `FOR UPDATE` y reportes JSON/CSV/PDF. Ver [`backend/README.md`](./backend/README.md).
- **`docker-compose.yml` & `.env.example`** — Despliegue reproducible para servidor local o VPS.
- **`graphify-out/`** — Grafo de conocimiento arquitectónico del proyecto (`GRAPH_REPORT.md`, `graph.html`, `graph.json`).

## Inicio Rápido (Backend + PostgreSQL 16)

```bash
cp .env.example .env
docker compose up -d --build
```

Documentación interactiva OpenAPI disponible en `http://localhost:8000/docs`.
