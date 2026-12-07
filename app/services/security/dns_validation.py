"""DNS resolution and public-address validation for outbound requests."""

from __future__ import annotations

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from app.services.security.outbound_policy import (
    OutboundPolicyError,
    normalize_outbound_hostname,
)

AddressInfo = Sequence[tuple[Any, Any, Any, Any, tuple[Any, ...]]]
DNSLookup = Callable[[str], Awaitable[AddressInfo]]


class DNSValidationError(OutboundPolicyError):
    """Raised when DNS resolution is unsafe or unsuccessful."""


DNSResolutionError = DNSValidationError


@dataclass(frozen=True, slots=True)
class ValidatedDNSResult:
    hostname: str
    addresses: tuple[str, ...]


def validate_public_ip(address: str) -> str:
    try:
        parsed = ipaddress.ip_address(address)
    except (TypeError, ValueError) as exc:
        raise DNSValidationError("DNS returned an invalid IP address.") from exc

    if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped is not None:
        parsed = parsed.ipv4_mapped

    if not parsed.is_global:
        raise DNSValidationError("DNS resolution included a prohibited IP address.")

    return str(parsed)


def validate_public_addresses(addresses: Iterable[str]) -> tuple[str, ...]:
    """Validate and normalize every address returned by a resolver."""
    validated = {validate_public_ip(address) for address in addresses}

    if not validated:
        raise DNSValidationError("Hostname did not resolve to an address.")

    return tuple(sorted(validated))


async def _system_lookup(hostname: str) -> AddressInfo:
    loop = asyncio.get_running_loop()
    return await loop.getaddrinfo(
        hostname,
        None,
        family=socket.AF_UNSPEC,
        type=socket.SOCK_STREAM,
    )


async def resolve_public_addresses(
    hostname: str,
    *,
    timeout_seconds: float = 3.0,
    lookup: DNSLookup | None = None,
) -> ValidatedDNSResult:
    """Resolve a hostname and reject empty, malformed, or non-public answers."""
    normalized = normalize_outbound_hostname(hostname)

    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int | float)
        or not 0 < timeout_seconds <= 10
    ):
        raise DNSValidationError("Invalid DNS timeout.")

    try:
        ipaddress.ip_address(normalized)
    except ValueError:
        pass
    else:
        return ValidatedDNSResult(
            hostname=normalized,
            addresses=(validate_public_ip(normalized),),
        )

    try:
        records = await asyncio.wait_for(
            (lookup or _system_lookup)(normalized),
            timeout=timeout_seconds,
        )
    except (OSError, asyncio.TimeoutError) as exc:
        raise DNSValidationError("DNS resolution failed or timed out.") from exc

    try:
        addresses = validate_public_addresses(record[4][0] for record in records)
    except (IndexError, TypeError) as exc:
        raise DNSValidationError("DNS returned an invalid address.") from exc

    return ValidatedDNSResult(hostname=normalized, addresses=addresses)


__all__ = [
    "DNSValidationError",
    "DNSResolutionError",
    "ValidatedDNSResult",
    "resolve_public_addresses",
    "validate_public_ip",
    "validate_public_addresses",
]
