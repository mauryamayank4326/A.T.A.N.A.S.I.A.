
# Deployment Runbook

## 1. Prerequisites

- Docker Engine
- Docker Compose plugin
- Access to the application repository

## 2. Prepare Configuration

```bash
cp .env.compose.example .env.compose
```

Edit the configuration and supply approved
credentials where required.

Never commit the populated environment file.

Compose defines two services: `app` (FastAPI) and `proxy` (Nginx). The app
reads `.env.compose`, but Compose overrides `MAURYA_DATABASE_URL` to use
`/app/data/maurya.db` on the `maurya_data` named volume. The proxy binds to
`127.0.0.1:8080`; the app port is exposed only on the internal Compose network.

## 3. Validate Configuration

```bash
docker compose config --quiet
```

Resolve configuration errors before deployment.

## 4. Build and Start

```bash
docker compose build
docker compose up -d
```

## 5. Inspect Services

```bash
docker compose ps
docker compose logs --tail=100 app proxy
```

## 6. Health Check

```bash
curl -fsS http://127.0.0.1:8080/api/v1/health
```

The application endpoint is `/api/v1/health`. Nginx also provides `/health`
as a proxy alias. The app container has its own health check, and the proxy
waits for the app to become healthy before starting.

## 7. Stop Services

```bash
docker compose down
```

This preserves named volumes.

Do not use `docker compose down -v` unless
database volume deletion is intentional.

## 8. Backup

Create a consistent SQLite backup using SQLite's
backup mechanism or a coordinated database
shutdown procedure.

Preserve the database and any required operational
configuration separately.

## 9. Restore

Restore during a maintenance window. Keep a separate copy of the current
database before replacing it, and stop the app so no writer can modify the
SQLite database:

```bash
docker compose stop app
docker compose cp /path/to/verified-backup.db app:/app/data/restore.db
```

Use the SQLite backup API from a one-off app container to restore the file,
then run an integrity check before restarting the service:

```bash
docker compose run --rm --no-deps --entrypoint python app -c \
	"import sqlite3; source=sqlite3.connect('/app/data/restore.db'); target=sqlite3.connect('/app/data/maurya.db'); source.backup(target); target.close(); source.close()"
docker compose run --rm --no-deps --entrypoint python app -c \
	"import sqlite3; db=sqlite3.connect('/app/data/maurya.db'); print(db.execute('PRAGMA integrity_check').fetchone()[0]); db.close()"
docker compose start app
```

Confirm the integrity check prints `ok`, then verify the health endpoint. Keep
the pre-restore copy until application data has been checked.

## 10. Production Considerations

Before public deployment:

- Configure TLS.
- Restrict inbound network access.
- Configure secure secret storage.
- Establish database backup and restoration procedures.
- Monitor application logs and health.
- Review container image versions.
- Test recovery procedures.
