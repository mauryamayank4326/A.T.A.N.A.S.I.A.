
# M.A.U.R.Y.A. Docker Deployment

## Requirements

- Docker Engine
- Docker CLI
- A valid production requirements.txt
- Application environment configuration

## Build the image

From the repository root:

```bash
docker build -t maurya:day46 .
```

## Run the container

```bash
docker run -d \
  --name maurya-api \
  -p 8000:8000 \
  --env-file .env \
  --mount source=maurya-data,target=/app/data \
  maurya:day46
```

Create the named volume before running:

```bash
docker volume create maurya-data
```

## SQLite and volume safety

The default database URL stores the database at `/app/data/osint.db` in the
container. SQLite WAL mode can create `osint.db-wal` and `osint.db-shm`
alongside the database. Keep all of these files on the same persistent volume:
mount the entire `/app/data` directory as shown above, not only the database
file.

Verify that the mounted volume is writable by the non-root application user
before relying on it:

```bash
docker exec --user maurya maurya-api python -c \
  "import tempfile; tempfile.NamedTemporaryFile(dir='/app/data').close()"
```

A newly created named volume may not have the expected ownership in every
deployment environment. Resolve any permission issue before running the
application; do not work around it by running the service as root.

Do not run multiple application containers against the same SQLite database.
Use a database designed for multi-instance deployments if that is required.
Test a backup and restore strategy before production deployment.

## Persistent storage verification

Run this test during a maintenance window because recreating the container
causes brief downtime. First create a test file in the mounted data directory:

```bash
docker exec maurya-api \
  sh -c 'touch /app/data/container-write-test'
```

Recreate the container without removing the named volume:

```bash
docker stop maurya-api
docker rm maurya-api
docker run -d \
  --name maurya-api \
  -p 8000:8000 \
  --env-file .env \
  --mount source=maurya-data,target=/app/data \
  maurya:day46
```

Confirm the test file is still present, then remove it:

```bash
docker exec maurya-api \
  sh -c 'test -f /app/data/container-write-test && rm /app/data/container-write-test'
```

Do not pass `-v` to `docker rm`; that would remove anonymous volumes, and
removing the named volume explicitly would delete the persisted data.

## 4.7 Production hardening checklist

- [ ] Pin the Python base image to a tested version or digest.
- [ ] Pin application dependencies.
- [ ] Run the application as a non-root user.
- [ ] Keep secrets outside the image.
- [ ] Mount persistent application data.
- [ ] Verify filesystem ownership.
- [ ] Disable automatic redirects for outbound provider clients.
- [ ] Keep the application listening on the container interface.
- [ ] Verify the health endpoint.
- [ ] Review logs for credential leakage.
- [ ] Confirm generated static assets are present.
- [ ] Verify graceful shutdown behavior.

## Inspect container status

```bash
docker ps
docker inspect maurya-api
```

## View logs

```bash
docker logs -f maurya-api
```

## Inspect health status

```bash
docker inspect \
  --format='{{.State.Health.Status}}' \
  maurya-api
```

## Stop the container

```bash
docker stop maurya-api
```

## Remove the container

```bash
docker rm maurya-api
```

The named volume should be retained when replacing the
container so that SQLite data remains available.


# M.A.U.R.Y.A. Docker Compose Operations

## Prerequisites

- Docker Engine
- Docker Compose v2
- Existing M.A.U.R.Y.A. Dockerfile

## Prepare environment

```bash
cp .env.compose.example .env.compose
```

Edit `.env.compose` and provide the required settings.

## Validate configuration

```bash
docker compose config
```

## Build services

```bash
docker compose build
```

## Start deployment

```bash
docker compose up -d
```

## Check services

```bash
docker compose ps
```

## View application logs

```bash
docker compose logs -f app
```

## View proxy logs

```bash
docker compose logs -f proxy
```

## Verify application

```bash
curl -i http://127.0.0.1:8080/health
```

## Stop services

```bash
docker compose down
```

The named database volume is retained.

## Rebuild after application changes

```bash
docker compose build app
docker compose up -d --no-deps app
```

## Database volume

The application database is stored in the
`maurya_data` named Docker volume.

Do not use `docker compose down -v` during
normal upgrades because it deletes Compose-managed
volumes and can destroy database data.

