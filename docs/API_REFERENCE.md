
# API Reference

## Base URLs

- Local application: `http://127.0.0.1:8000`
- Docker Compose proxy: `http://127.0.0.1:8080`

The versioned API prefix defaults to `/api/v1` and can be changed with
`MAURYA_API_PREFIX`. The Docker proxy also exposes `/health` as an alias for
the versioned application health endpoint.

## Health

`GET /api/v1/health` checks application and database availability. It returns
`200` with `status`, `service`, and `database` fields when healthy, or `503`
when the database is unavailable.

## Scans

`POST /api/v1/scans` creates a scan for an existing target. The request body
contains `target_id`; success returns `201` with the created scan. A missing
target returns `404`. The route may return `409` for a data conflict or `500`
if scan creation fails.

The route launches Shodan and TCP-port tasks when the parsed
`Settings.shodan_api_key` is not `None`. If the environment variable is
omitted, the scan remains pending without starting tasks. A blank value is
currently parsed as an empty secret and still starts both tasks; Shodan then
reports a configuration error while TCP probing runs. There is no public
target-creation route.

## Analytics

- `GET /api/v1/analytics/overview` returns scan and asset summary metrics.
- `GET /api/v1/analytics/assets` returns asset distribution information.

## Exports

- `GET /api/v1/exports/scans/{scan_id}/subdomains.csv`
- `GET /api/v1/exports/scans/{scan_id}/ports.csv`
- `GET /api/v1/exports/scans/{scan_id}/emails.csv`
- `GET /api/v1/exports/scans/{scan_id}.json`

Export routes return `404` when the scan does not exist. JSON report
generation can return `500` if its data cannot be processed.

## Dashboard

These server-rendered pages are registered outside the versioned API prefix:

- `GET /dashboard/`
- `GET /dashboard/analytics`
- `GET /dashboard/targets`
- `GET /dashboard/targets/{target_id}`
- `GET /dashboard/telemetry`

The target detail page returns `404` if the target does not exist. The target
list and telemetry pages accept pagination and filtering query parameters.
