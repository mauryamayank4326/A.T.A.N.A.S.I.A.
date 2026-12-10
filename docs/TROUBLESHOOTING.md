# Troubleshooting

Run commands from the repository root unless a section says otherwise. Do not
paste API keys or populated environment files into logs or issue reports.

## Development Setup

If `uvicorn`, `pytest`, or `ruff` is not found, activate the virtual environment
and install development requirements:

```bash
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

Use Python 3.10 through 3.13. The pinned dependency set does not currently
install on Python 3.14. Some Linux installations also require the OS package
that provides `venv`/`ensurepip` for the selected Python version.

If startup fails with a settings validation error, check `.env` values. Valid
environments are `development`, `test`, `staging`, and `production`; log levels
are `DEBUG`, `INFO`, `WARNING`, `ERROR`, and `CRITICAL`. `MAURYA_DATABASE_URL`
must use the `sqlite+aiosqlite` driver.

## Health Check Fails

For local development, check the API and database together:

```bash
curl -i http://127.0.0.1:8000/api/v1/health
```

For Compose, check service state and logs, then retry the proxy endpoint:

```bash
docker compose ps
docker compose logs --tail=100 app proxy
curl -i http://127.0.0.1:8080/api/v1/health
```

An HTTP `503` means the application could not query SQLite. Check the app logs,
the configured database URL, and whether the database directory or named
volume is writable. Compose stores its database in the `maurya_data` volume.
The proxy health alias is `http://127.0.0.1:8080/health`.

## Compose Does Not Start

If configuration reports a missing `.env.compose`, create it from the supplied
example and validate again:

```bash
cp .env.compose.example .env.compose
docker compose config --quiet
```

If Docker reports permission denied for its socket, use the machine's
approved Docker access method. On systems where administrative invocation is
required, prefix Compose commands with `sudo`; Docker access grants powerful
host-level privileges.

If the proxy cannot bind port 8080, stop the process using that port or change
the published host port in `compose.yaml`, then use the new port in health
check URLs. The service is bound to `127.0.0.1` by default, not all host
interfaces.

## Scan Does Not Run

`POST /api/v1/scans` requires an existing target. A `404` with
`TARGET_NOT_FOUND` means the target must first be added through application
code or the database; there is no public target-creation endpoint.

If `MAURYA_SHODAN_API_KEY` is omitted, the scan is stored in `pending` state
without reconnaissance tasks. The current example env files assign the key an
empty value; Pydantic parses that as an empty `SecretStr`, which still starts
the Shodan and TCP tasks. Shodan reports a configuration error, while TCP
probing still runs. To skip both tasks, remove the variable from the env file
instead of leaving it blank. Only run TCP checks against authorized targets.

When a non-empty Shodan key is supplied, verify its validity and provider
access if Shodan reports an authentication or rate-limit error. Do not include
the key in logs or support requests.

## Data Disappears After Restart

Compose persists the database in the `maurya_data` named volume. Plain
`docker compose down` preserves it. `docker compose down -v` removes the
volume and its database; use that only when deleting the data is intentional.