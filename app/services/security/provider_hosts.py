"""Exact host allowlists for application-controlled provider endpoints."""

from app.services.security.outbound_policy import (
    OutboundPolicyError,
    validate_redirect_url,
)

CRTSH_ALLOWED_HOSTS = frozenset({"crt.sh"})
SHODAN_ALLOWED_HOSTS = frozenset({"api.shodan.io"})


def validate_provider_redirect(
    current_url: str,
    location: str | None,
    *,
    allowed_hosts: frozenset[str],
) -> str:
    """Resolve a provider redirect and enforce its exact host allowlist."""
    if not location:
        raise OutboundPolicyError("Provider redirect is missing a Location header.")

    return validate_redirect_url(
        current_url,
        location,
        allowed_hosts=allowed_hosts,
    )


__all__ = [
    "CRTSH_ALLOWED_HOSTS",
    "SHODAN_ALLOWED_HOSTS",
    "validate_provider_redirect",
]
