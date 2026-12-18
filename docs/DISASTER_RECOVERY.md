# Disaster Recovery & Backup Runbook (`docs/DISASTER_RECOVERY.md`)

## 1. Recovery Objectives (Target)
- **RTO (Recovery Time Objective)**: `< 10 minutes` via container redeployment + `pg_restore`
- **RPO (Recovery Point Objective)**: `<= 24 hours` (or `<= 1 hour` with scheduled logical backups)

## 2. Database Backup Procedure
Run `scripts/backup_postgres.sh` (requires `DATABASE_URL` pointing to PostgreSQL):
```bash
DATABASE_URL="postgresql://opstwin:PASSWORD@HOST:5432/opstwin" ./scripts/backup_postgres.sh ./backups
```
This creates a compressed custom-format dump (`opstwin_<UTC_TIMESTAMP>.dump`) and a SHA-256 verification checksum (`.sha256`).

## 3. Database Restoration Procedure
```bash
DATABASE_URL="postgresql://opstwin:PASSWORD@HOST:5432/opstwin" ./scripts/restore_postgres.sh ./backups/opstwin_<UTC_TIMESTAMP>.dump
```
The script verifies the `.sha256` checksum before running `pg_restore --clean --if-exists`.

## 4. Application & Migration Rollback
1. If an Alembic schema migration causes issues:
   ```bash
   cd backend
   alembic downgrade -1
   ```
2. If an application container release degrades `/ready` or `/health`:
   - Re-deploy the prior verified commit via `.github/workflows/deploy.yml` (or Infriqa Studio rollback).
   - Confirm `GET /ready` returns `{"ready": true, "database": "connected"}` and `opstwin_database_connected 1.0` appears in `/metrics`.
