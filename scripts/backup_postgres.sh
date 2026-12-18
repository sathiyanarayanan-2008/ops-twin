#!/usr/bin/env bash
# Logical PostgreSQL backup using pg_dump (custom compressed format + SHA-256 checksum).
set -euo pipefail

BACKUP_DIR="${1:-./backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$BACKUP_DIR"

if [ -z "${DATABASE_URL:-}" ]; then
  echo "ERROR: DATABASE_URL must be set (e.g. postgresql://user:pass@host:5432/opstwin)" >&2
  exit 1
fi

OUT_FILE="${BACKUP_DIR}/opstwin_${TIMESTAMP}.dump"
pg_dump --format=custom --no-owner --no-privileges "$DATABASE_URL" -f "$OUT_FILE"
sha256sum "$OUT_FILE" > "${OUT_FILE}.sha256"
echo "Backup created: $OUT_FILE"
