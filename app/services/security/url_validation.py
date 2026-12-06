
from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

from app.core.validation import InputValidationError


def validate_hostname(hostname: str) -> str:
    """Normalize a hostname and reject local or non-public IP destinations."""
    normalized = hostname.rstrip(".").lower()

    if normalized in {"localhost", "localhost.localdomain"}:
        raise InputValidationError("Localhost URLs are not allowed.")

    try:
        address = ipaddress.ip_address(normalized)
    except ValueError:
        return normalized

    if not address.is_global:
        raise InputValidationError("Non-public IP addresses are not allowed.")

    return normalized


def validate_http_url(value: str) -> str:
    """
    Perform defensive URL pre-validation.

    This does not provide complete SSRF protection. DNS resolution,
    redirect validation and connection-time IP enforcement are required
    in the HTTP transport layer.
    """
    if not isinstance(value, str):
        raise InputValidationError("URL must be a string.")

    candidate = value.strip()

    if not candidate or len(candidate) > 2048:
        raise InputValidationError("URL is empty or too long.")

    if any(ord(char) < 32 or ord(char) == 127 for char in candidate):
        raise InputValidationError("URL contains control characters.")

    try:
        parsed = urlsplit(candidate)
    except ValueError as exc:
        raise InputValidationError("URL is malformed.") from exc

    if parsed.scheme.lower() not in {"http", "https"}:
        raise InputValidationError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.netloc or not parsed.hostname:
        raise InputValidationError("URL must contain a hostname.")

    if parsed.username is not None or parsed.password is not None:
        raise InputValidationError("URL credentials are not allowed.")

    if parsed.fragment:
        raise InputValidationError("URL fragments are not allowed.")

    try:
        port = parsed.port
    except ValueError as exc:
        raise InputValidationError("URL port is invalid.") from exc

    if port is not None and not 1 <= port <= 65535:
        raise InputValidationError("URL port is invalid.")

    validate_hostname(parsed.hostname)

    return candidate
