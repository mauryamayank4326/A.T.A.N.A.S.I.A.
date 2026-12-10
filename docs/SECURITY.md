
# Security Documentation

## 1. Authorized Use

M.A.U.R.Y.A. is intended for authorized security
research and reconnaissance.

Users are responsible for ensuring that target systems
are within their permitted scope.

## 2. Authentication and Exposure

The API and dashboard do not currently implement user authentication or
authorization. Compose binds the proxy to loopback by default. Do not expose
the service publicly without an authenticated access layer and network
controls.

## 3. Secret Management

- Keep API credentials in local environment files
  or an approved secret-management system.
- Do not commit credentials.
- Use Pydantic SecretStr for sensitive settings
  where appropriate.
- Avoid including secrets in logs or error responses.

## 4. Input Validation

Validate and normalize domains, ports, search inputs,
and other externally supplied values.

Reject malformed and unsupported values before
they reach provider clients or network operations.

## 5. Outbound Request Security

Use fixed provider endpoints and explicit host
allowlists where applicable.

Disable automatic redirects unless redirect targets
are validated.

URL parsing and DNS inspection alone do not guarantee
protection against DNS rebinding or connection-time
address changes.

## 6. Network Probing

Use bounded concurrency and timeouts.

Do not use active TCP probing against systems without
authorization.

## 7. Export Security

CSV exports must neutralize spreadsheet formula
injection risks.

JSON exports must avoid exposing credentials or
unnecessary sensitive operational details.

## 8. Deployment

- Run the application as a non-root user.
- Restrict exposed network ports.
- Use TLS before exposing the service publicly.
- Protect environment files.
- Maintain database backups.
- Do not scale multiple application containers
  against one SQLite database volume without
  an appropriate concurrency architecture.
