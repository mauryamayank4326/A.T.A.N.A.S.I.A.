
# Database Documentation

## Engine and Initialization

The application uses SQLAlchemy's async engine with SQLite and `aiosqlite`.
Each connection enables WAL mode, `synchronous=NORMAL`, foreign keys, and a
5-second busy timeout. At startup, SQLAlchemy `create_all` creates missing
tables; it does not migrate or alter existing tables.

Every model has a UUID primary key named `id` and UTC `created_at` and
`updated_at` timestamps.

## Entities

| Model | Table | Model-specific columns and constraints |
| --- | --- | --- |
| `Target` | `targets` | `domain` is a required, unique 253-character string. |
| `Scan` | `scans` | Required `target_id` foreign key; `status` is `pending`, `running`, `completed`, or `failed`; nullable `started_at` and `completed_at`. |
| `Subdomain` | `subdomains` | Required `scan_id`, `fqdn`, and `source`; unique per `(scan_id, fqdn)`. |
| `ExposedPort` | `exposed_ports` | Required `scan_id`, `host`, `port`, and `protocol`; optional `service_name`; port must be 1-65535 and protocol `tcp` or `udp`; unique per `(scan_id, host, port, protocol)`. |
| `DiscoveredEmail` | `discovered_emails` | Required `scan_id`, `email_address`, and `source`; non-empty address/source; unique per `(scan_id, email_address)`. |

## Relationships

- One target can own multiple scans; each scan belongs to one target.
- One scan can have multiple subdomain, exposed-port, and discovered-email
  records; each observation belongs to one scan.
- Deleting a target or scan cascades to its dependent records.

The scan creation API currently runs Shodan and TCP tasks when
`Settings.shodan_api_key` is not `None`. A blank environment value is parsed
as an empty `SecretStr` and still triggers those tasks; omit the variable
entirely to disable them. Email observations have an ORM model but are not yet
wired into that scan persistence workflow.

## Transactions and Backups

Transaction ownership belongs to the persistence operation that commits.
Roll back failed transactions and avoid committing from lower-level helpers
unless their contract explicitly owns the transaction.

WAL databases may have active `-wal` and `-shm` files. Use SQLite's backup
mechanism or stop coordinated writers before backing up; copying only the main
database file during active writes may produce an inconsistent backup.
