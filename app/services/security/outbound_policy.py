
from __future__ import annotations

import ipaddress
from urllib.parse import urljoin, urlsplit


class OutboundPolicyError(ValueError):
    """Raised when an outbound destination violates security policy."""


def normalize_outbound_hostname(hostname: str) -> str:
    if not isinstance(hostname, str) or not hostname:
        raise OutboundPolicyError("A hostname is required.")

    hostname = hostname.rstrip(".").lower()

    try:
        return hostname.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise OutboundPolicyError("Invalid hostname.") from exc


def validate_outbound_url(
    url: str,
    *,
    allowed_hosts: set[str] | frozenset[str] | None = None,
) -> str:
    """
    Validate URL structure and optional exact hostname allowlist.

    This is not a substitute for connection-time DNS/IP enforcement.
    """
    if not isinstance(url, str) or not url or len(url) > 2048:
        raise OutboundPolicyError("Invalid outbound URL.")

    if any(ord(char) < 32 or ord(char) == 127 for char in url):
        raise OutboundPolicyError("URL contains control characters.")

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise OutboundPolicyError("Malformed outbound URL.") from exc

    if parsed.scheme.lower() not in {"http", "https"}:
        raise OutboundPolicyError("Only HTTP and HTTPS are permitted.")

    if not parsed.hostname or not parsed.netloc:
        raise OutboundPolicyError("URL hostname is required.")

    if parsed.username is not None or parsed.password is not None:
        raise OutboundPolicyError("URL credentials are prohibited.")

    if parsed.fragment:
        raise OutboundPolicyError("URL fragments are prohibited.")

    if port is not None and not 1 <= port <= 65535:
        raise OutboundPolicyError("Invalid destination port.")

    hostname = normalize_outbound_hostname(parsed.hostname)

    if hostname == "localhost" or hostname.endswith(".localhost"):
        raise OutboundPolicyError("Localhost destinations are prohibited.")

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        address = None

    if address is not None and not address.is_global:
        raise OutboundPolicyError("Non-public IP destinations are prohibited.")

    if allowed_hosts is not None:
        normalized_allowlist = {
            normalize_outbound_hostname(host)
            for host in allowed_hosts
        }

        if hostname not in normalized_allowlist:
            raise OutboundPolicyError("Destination host is not allowlisted.")

    return url


def validate_redirect_url(
    current_url: str,
    location: str,
    *,
    allowed_hosts: set[str] | frozenset[str],
) -> str:
    """Resolve and validate a redirect before following it."""
    if not location or len(location) > 2048:
        raise OutboundPolicyError("Invalid redirect location.")

    if any(ord(char) < 32 or ord(char) == 127 for char in location):
        raise OutboundPolicyError("Redirect contains control characters.")

    destination = urljoin(current_url, location)

    return validate_outbound_url(
        destination,
        allowed_hosts=allowed_hosts,
    )
