
# Changelog

All notable changes to M.A.U.R.Y.A. are documented here.

This project follows Semantic Versioning.

## [1.0.0] - Unreleased

### Added

- Modular FastAPI application foundation.
- Asynchronous database access using SQLAlchemy.
- SQLite persistence architecture.
- Target and scan management foundations.
- Passive reconnaissance provider integrations.
- Shodan host intelligence integration.
- Asynchronous TCP port observations.
- Initial service banner identification.
- Concurrent reconnaissance orchestration.
- Scan lifecycle management.
- Email extraction service.
- Dashboard and target management views.
- Reconnaissance telemetry tables.
- Analytics and asset distribution visualizations.
- CSV reconnaissance exports.
- Normalized JSON exports.
- Input validation and outbound security controls.
- Provider timeout and retry handling.
- SQLite resilience and concurrency test foundations.
- Docker containerization.
- Docker Compose deployment configuration.
- GitHub Actions CI and Docker build workflows.
- Technical and deployment documentation.

### Security

- Configuration validation.
- Secret representation for sensitive settings.
- Bounded network operations.
- Outbound provider destination restrictions.
- CSV formula-injection mitigation.
- Container execution as a non-root user.

### Documentation

- Architecture documentation.
- API reference.
- Database documentation.
- Security documentation.
- Deployment runbook.
- Development guide.
- Troubleshooting guide.

### Notes

The feature list was reviewed against the current implementation and tests.
The crt.sh, WHOIS, passive-reconnaissance, and email-extraction helpers exist,
but they are not all wired into the HTTP scan workflow; email extraction is
not connected to scan-result persistence. The scan endpoint currently starts
Shodan and TCP tasks when the configured Shodan key is not `None`. See
`docs/ARCHITECTURE.md` for these integration boundaries.

This release remains unreleased until the v1.0.0 source tag and published
artifacts have been verified.
