"""HTTPX transport that pins each outbound connection to validated DNS."""

from __future__ import annotations

import contextvars
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from app.services.security.dns_validation import (
    DNSValidationError,
    ValidatedDNSResult,
    resolve_public_addresses,
    validate_public_addresses,
)
from app.services.security.outbound_policy import (
    OutboundPolicyError,
    normalize_outbound_hostname,
    validate_outbound_url,
)

AddressResolver = Callable[[str], Awaitable[ValidatedDNSResult]]
AddressMap = dict[tuple[str, int], tuple[str, ...]]

_validated_addresses: contextvars.ContextVar[AddressMap | None] = contextvars.ContextVar(
    "validated_outbound_addresses",
    default=None,
)


class _PinnedNetworkBackend:
    def __init__(self, backend: Any) -> None:
        self._backend = backend

    async def connect_tcp(
        self,
        host: str,
        port: int,
        timeout: float | None = None,
        local_address: str | None = None,
        socket_options: Any = None,
    ) -> Any:
        normalized_host = normalize_outbound_hostname(host)
        addresses = (_validated_addresses.get() or {}).get((normalized_host, port))

        if not addresses:
            raise httpx.ConnectError("No validated address is available.")

        return await self._backend.connect_tcp(
            host=addresses[0],
            port=port,
            timeout=timeout,
            local_address=local_address,
            socket_options=socket_options,
        )

    async def connect_unix_socket(
        self,
        path: str,
        timeout: float | None = None,
        socket_options: Any = None,
    ) -> Any:
        return await self._backend.connect_unix_socket(
            path=path,
            timeout=timeout,
            socket_options=socket_options,
        )

    async def sleep(self, seconds: float) -> None:
        await self._backend.sleep(seconds)


class PinnedAsyncHTTPTransport(httpx.AsyncHTTPTransport):
    """Validate every request and pin new sockets to its vetted DNS answer."""

    def __init__(
        self,
        *,
        resolver: AddressResolver = resolve_public_addresses,
        limits: httpx.Limits | None = None,
    ) -> None:
        super().__init__(
            verify=True,
            trust_env=False,
            http1=True,
            http2=False,
            limits=limits or httpx.Limits(),
            proxy=None,
            retries=0,
        )
        self._resolver = resolver
        self._pool._network_backend = _PinnedNetworkBackend(self._pool._network_backend)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        try:
            validate_outbound_url(str(request.url))
            hostname = normalize_outbound_hostname(request.url.host)
            port = request.url.port or (443 if request.url.scheme == "https" else 80)
            result = await self._resolver(hostname)
            if result.hostname != hostname:
                raise DNSValidationError("DNS result hostname did not match request host.")
            addresses = validate_public_addresses(result.addresses)
        except OutboundPolicyError as exc:
            raise httpx.ConnectError(
                "Outbound destination rejected by policy.",
                request=request,
            ) from exc

        current = _validated_addresses.get() or {}
        updated = {**current, (hostname, port): addresses}
        token = _validated_addresses.set(updated)

        try:
            return await super().handle_async_request(request)
        finally:
            _validated_addresses.reset(token)


def create_safe_async_client(*, timeout: float = 10.0) -> httpx.AsyncClient:
    """Create a client using pinned connections without automatic redirects."""
    return httpx.AsyncClient(
        transport=PinnedAsyncHTTPTransport(),
        follow_redirects=False,
        timeout=timeout,
        trust_env=False,
    )


__all__ = ["PinnedAsyncHTTPTransport", "create_safe_async_client"]
