
from __future__ import annotations

import math
import re
from ipaddress import ip_address


class InputValidationError(ValueError):
    """Raised when an application input fails validation."""


_DOMAIN_LABEL = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$"
)


def normalize_domain(value: str) -> str:
    """
    Validate and normalize a DNS hostname.

    Internationalized domain names are converted to ASCII IDNA form.
    A trailing DNS root dot is removed.
    """
    if not isinstance(value, str):
        raise InputValidationError("Domain must be a string.")

    candidate = value.strip(" ")

    if not candidate:
        raise InputValidationError("Domain cannot be empty.")

    if len(candidate) > 253:
        raise InputValidationError("Domain is too long.")

    if any(ord(char) < 33 or ord(char) == 127 for char in candidate):
        raise InputValidationError("Domain contains invalid characters.")

    candidate = candidate.rstrip(".")

    if not candidate:
        raise InputValidationError("Domain is invalid.")

    try:
        ascii_domain = candidate.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise InputValidationError("Domain is invalid.") from exc

    if len(ascii_domain) > 253:
        raise InputValidationError("Domain is too long.")

    # This validator accepts DNS hostnames, not IP literals.
    try:
        ip_address(ascii_domain)
    except ValueError:
        pass
    else:
        raise InputValidationError("An IP address is not a domain.")

    labels = ascii_domain.split(".")

    if len(labels) < 2:
        raise InputValidationError(
            "A fully qualified domain name is required."
        )

    if any(not _DOMAIN_LABEL.fullmatch(label) for label in labels):
        raise InputValidationError("Domain contains an invalid label.")

    if len(labels[-1]) < 2:
        raise InputValidationError("Domain suffix is invalid.")

    return ascii_domain


def validate_port(value: int) -> int:
    """Validate a TCP or UDP port number."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise InputValidationError("Port must be an integer.")

    if not 1 <= value <= 65535:
        raise InputValidationError("Port must be between 1 and 65535.")

    return value


def validate_port_list(
    ports: list[int],
    *,
    max_ports: int = 256,
) -> list[int]:
    """Validate, deduplicate and preserve the order of port values."""
    if not isinstance(ports, list):
        raise InputValidationError("Ports must be provided as a list.")

    if isinstance(max_ports, bool) or not isinstance(max_ports, int):
        raise InputValidationError("Port limit must be an integer.")

    if max_ports < 1:
        raise InputValidationError("Port limit must be positive.")

    if len(ports) > max_ports:
        raise InputValidationError(
            f"No more than {max_ports} ports may be requested."
        )

    normalized: list[int] = []
    seen: set[int] = set()

    for port in ports:
        valid_port = validate_port(port)

        if valid_port not in seen:
            normalized.append(valid_port)
            seen.add(valid_port)

    return normalized


def validate_bounded_integer(
    value: int,
    *,
    minimum: int,
    maximum: int,
    field_name: str,
) -> int:
    """Validate an integer within an explicitly bounded range."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise InputValidationError(f"{field_name} must be an integer.")

    if not minimum <= value <= maximum:
        raise InputValidationError(
            f"{field_name} must be between {minimum} and {maximum}."
        )

    return value


def validate_finite_positive_float(value: float) -> float:
    """Validate a finite, positive floating-point value."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise InputValidationError("Value must be numeric.")

    if not math.isfinite(value) or value <= 0:
        raise InputValidationError("Value must be a finite positive number.")

    return float(value)


def validate_search_text(
    value: str,
    *,
    max_length: int = 200,
) -> str:
    """Validate user-supplied dashboard search text."""
    if not isinstance(value, str):
        raise InputValidationError("Search text must be a string.")

    candidate = value.strip()

    if len(candidate) > max_length:
        raise InputValidationError("Search text is too long.")

    if any(ord(char) < 32 and char not in "\t" for char in candidate):
        raise InputValidationError(
            "Search text contains control characters."
        )

    return candidate


def escape_like_pattern(value: str) -> str:
    """
    Escape SQL LIKE wildcard characters.

    Use this together with SQLAlchemy's `escape='\\'` argument.
    This is not a replacement for bound SQL parameters.
    """
    return (
        value
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
