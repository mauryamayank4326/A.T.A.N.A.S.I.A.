import asyncio

import pytest

from app.core.validation import InputValidationError
from app.services.security.dns_validation import (
    DNSResolutionError,
    DNSValidationError,
    resolve_public_addresses,
    validate_public_ip,
)
from app.services.security.url_validation import validate_http_url


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://example.com/path",
        "https://example.com:8443/health",
    ],
)
def test_accepts_http_urls(url):
    assert validate_http_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com",
        "http://localhost/",
        "http://127.0.0.1/",
        "http://10.0.0.1/",
        "http://172.16.0.1/",
        "http://192.168.1.1/",
        "http://169.254.169.254/",
        "http://[::1]/",
        "http://[fc00::1]/",
        "http://[fe80::1]/",
        "http://user:password@example.com/",
        "https://example.com/#fragment",
        "https://example.com:invalid/",
        "",
    ],
)
def test_rejects_unsafe_url_structures(url):
    with pytest.raises(InputValidationError):
        validate_http_url(url)


@pytest.mark.asyncio
async def test_dns_resolution_rejects_mixed_public_and_private_answers():
    async def lookup(hostname):
        return [
            (2, 1, 6, "", ("93.184.216.34", 0)),
            (2, 1, 6, "", ("10.0.0.1", 0)),
        ]

    with pytest.raises(DNSResolutionError):
        await resolve_public_addresses("example.com", lookup=lookup)


@pytest.mark.asyncio
async def test_dns_resolution_returns_all_validated_public_answers():
    async def lookup(hostname):
        return [
            (2, 1, 6, "", ("93.184.216.34", 0)),
            (10, 1, 6, "", ("2606:2800:220:1:248:1893:25c8:1946", 0, 0, 0)),
        ]

    result = await resolve_public_addresses("example.com", lookup=lookup)

    assert result.hostname == "example.com"
    assert result.addresses == (
        "2606:2800:220:1:248:1893:25c8:1946",
        "93.184.216.34",
    )


@pytest.mark.asyncio
async def test_dns_resolution_rejects_lookup_failures():
    async def lookup(hostname):
        raise OSError("resolver unavailable")

    with pytest.raises(DNSResolutionError):
        await resolve_public_addresses("example.com", lookup=lookup)


@pytest.mark.asyncio
async def test_dns_resolution_times_out_safely():
    async def lookup(hostname):
        await asyncio.Event().wait()

    with pytest.raises(DNSResolutionError, match="failed or timed out"):
        await resolve_public_addresses(
            "example.com",
            timeout_seconds=0.01,
            lookup=lookup,
        )


def test_validate_public_ip_normalizes_ipv4_mapped_ipv6():
    assert validate_public_ip("::ffff:93.184.216.34") == "93.184.216.34"


def test_validate_public_ip_rejects_mapped_private_ipv4():
    with pytest.raises(DNSValidationError):
        validate_public_ip("::ffff:10.0.0.1")
