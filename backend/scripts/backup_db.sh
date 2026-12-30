#!/usr/bin/env bash
# Script de respaldo diario PostgreSQL (T-013 / NFR-REC-01)
# Uso: ./backend/scripts/backup_db.sh [directorio_destino]
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
POSTGRES_USER="${POSTGRES_USER:-gym_user}"
POSTGRES_DB="${POSTGRES_DB:-gym_db}"
TIMESTAMP="$(TZ=America/Bogota date +%Y-%m-%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/gym_${TIMESTAMP}.dump"

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

docker compose exec -T db pg_dump -U "${POSTGRES_USER}" -Fc "${POSTGRES_DB}" > "${OUT_FILE}"
chmod 600 "${OUT_FILE}"

# Eliminar respaldos mayores a RETENTION_DAYS días
find "${BACKUP_DIR}" -name "gym_*.dump" -type f -mtime +"${RETENTION_DAYS}" -delete

echo "Backup completado: ${OUT_FILE} ($(du -h "${OUT_FILE}" | cut -f1))"
