
# System Architecture

## Application

`app.main` constructs the FastAPI application, installs error handlers and
request-ID middleware, mounts static files at `/static`, and registers the
versioned API and dashboard routers. The default API prefix is `/api/v1`; the
HTML dashboard routes are under `/dashboard`.

The API router provides health, scan creation, analytics, and export routes.
Dashboard pages use Jinja2 templates and dashboard services for overview,
analytics, target listings, target details, and telemetry.

## Scan Execution

`POST /api/v1/scans` accepts a target ID and requires that target to exist.
The route stores a pending scan. When `Settings.shodan_api_key` is not `None`,
it creates Shodan and TCP-port tasks, runs them concurrently with bounded
timeouts, persists supported results, and advances the scan lifecycle. If the
variable is omitted, the scan is stored without starting either task. A blank
environment value currently becomes an empty `SecretStr`, so it still starts
the tasks; Shodan reports a configuration error while TCP probing runs.

The repository also contains crt.sh, WHOIS, passive-reconnaissance, and
email-extraction helpers. They are not all wired into the HTTP scan workflow;
email extraction is not currently connected to scan-result persistence.

## Persistence

SQLAlchemy async sessions use SQLite through `aiosqlite`. Connection setup
enables WAL, `synchronous=NORMAL`, foreign-key enforcement, and a five-second
busy timeout. Startup uses `create_all` to create missing tables; it does not
apply schema migrations to existing databases.

The ORM entities are `Target`, `Scan`, `Subdomain`, `ExposedPort`, and
`DiscoveredEmail`. See [Database](DATABASE.md) for columns, constraints, and
relationships.

## Operational Boundaries

- The application has no built-in user authentication or authorization.
- Active TCP probing requires explicit target authorization.
- Provider credentials must remain secret and are optional for Shodan tasks.
- Outbound protections do not eliminate every DNS-rebinding risk.
- SQLite is not designed for unrestricted multi-replica writes to one volume.
