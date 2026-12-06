
import socket

import pytest

from app.services.security.dns_validation import (
    DNSValidationError,
    resolve_public_addresses,
    validate_public_ip,
)


@pytest.mark.parametrize(
    "address",
    [
        "127.0.0.1",
        "10.0.0.1",
        "172.16.0.1",
        "192.168.1.1",
        "169.254.169.254",
        "::1",
        "fc00::1",
        "fe80::1",
    ],
)
def test_rejects_non_global_addresses(address):
    with pytest.raises(DNSValidationError):
        validate_public_ip(address)


def test_accepts_public_address():
    assert validate_public_ip("8.8.8.8") == "8.8.8.8"


@pytest.mark.asyncio
async def test_dns_rejects_mixed_public_and_private_answers(monkeypatch):
    loop = __import__("asyncio").get_running_loop()

    async def fake_getaddrinfo(*args, **kwargs):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 0),
            ),
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("127.0.0.1", 0),
            ),
        ]

    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)

    with pytest.raises(DNSValidationError):
        await resolve_public_addresses("example.com")


@pytest.mark.asyncio
async def test_dns_returns_validated_public_addresses(monkeypatch):
    loop = __import__("asyncio").get_running_loop()

    async def fake_getaddrinfo(*args, **kwargs):
        return [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("8.8.8.8", 0),
            )
        ]

    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)

    result = await resolve_public_addresses("example.com")

    assert result.hostname == "example.com"
    assert result.addresses == ("8.8.8.8",)
