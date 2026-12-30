# 13 — Estrategia de Despliegue e Infraestructura (`13-deployment-strategy.md`)

## 1. Topología de Despliegue (Docker Compose)
Despliegue simple en **un solo servidor** (VPS económico Ubuntu/Debian o Mini-PC local en el gimnasio) mediante **Docker Compose** con 3 servicios:

1. **`db` (`postgres:16-alpine`)**: Volumen persistente `pg_data`, healthcheck `pg_isready`, sin exposición pública del puerto `5432`.
2. **`backend` (`FastAPI + Uvicorn/Gunicorn`)**: Expone puerto interno `8000`, ejecuta `alembic upgrade head` al iniciar (o como paso previo controlado), escribe logs JSON a `stdout`.
3. **`frontend` (`Nginx`)**: Sirve el build estático de React/Vite y actúa como proxy inverso para `/api/v1/*` hacia `backend:8000`, terminando TLS/HTTPS.

---

## 2. Variables de Entorno (`.env.example`)
| Variable | Descripción | Ejemplo / Valor seguro |
|---|---|---|
| `DATABASE_URL` | Cadena de conexión PostgreSQL | `postgresql+psycopg://gym_user:...@db:5432/gym_db` |
| `JWT_SECRET_KEY` | Clave secreta >= 32 bytes generada aleatoriamente | `(openssl rand -hex 32)` |
| `JWT_ACCESS_EXPIRE_MIN` | Expiración access token | `30` |
| `JWT_REFRESH_EXPIRE_HOURS` | Expiración refresh token | `8` |
| `APP_ENV` | Entorno (`development` / `production`) | `production` |
| `CORS_ORIGINS` | Orígenes permitidos | `https://gimnasio.midominio.com` |
| `DEFAULT_TIMEZONE` | Zona horaria por defecto | `America/Bogota` |

> **Regla:** Nunca versionar archivos `.env` reales en Git.

---

## 3. Migraciones de Base de Datos
- Herramienta: **Alembic**.
- Flujo de actualización:
  1. Backup preventivo previo al deploy.
  2. `docker compose exec backend alembic upgrade head`.
  3. Reinicio controlado del contenedor `backend`.
- Toda migración debe incluir su función `downgrade()` probada para permitir rollback si fuese necesario.

---

## 4. Copias de Seguridad (Backups) y Recuperación
- **Backup diario automático:** Cron en el host (ej. `02:00 AM America/Bogota`) ejecutando:
  `docker compose exec -T db pg_dump -U gym_user -Fc gym_db > /backups/gym_$(date +%F).dump`
- **Retención:** 30 días locales + copia sincronizada fuera del servidor (ej. almacenamiento en la nube cifrado o disco externo si es servidor local).
- **Prueba de restauración:** Validar mensualmente restaurando un `.dump` en una base temporal.

---

## 5. Consideración Crítica: Impresora Térmica vs. Ubicación del Servidor
- **Escenario A (Servidor local en el gimnasio / Mini-PC):** El backend tiene acceso directo al puerto USB o a la IP LAN de la impresora; puede usar `ESCPOS_USB` o `ESCPOS_NETWORK`.
- **Escenario B (Servidor en VPS / Nube):** El backend **no** puede ver una impresora USB conectada al PC de recepción. En este escenario, el sistema usará `BROWSER_PRINT` (impresión directa desde Chrome/Edge con perfil de papel 58/80mm y `--kiosk-printing` opcional en recepción) o, si se requiere ESC/POS silencioso en nube, un pequeño servicio puente local en fase posterior.

---

## 6. Actualización y Rollback
- Etiquetar imágenes/commits por versión semántica (`v1.0.0`, `v1.1.0`).
- Ante un fallo en producción: restaurar versión previa de imagen/código (`git checkout <tag>` + `docker compose up -d --build`) y, si hubo cambio de esquema incompatible, ejecutar `alembic downgrade -1` o restaurar el snapshot previo.
