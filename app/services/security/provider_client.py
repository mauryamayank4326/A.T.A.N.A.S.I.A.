"""Shared HTTPX client configuration for fixed provider integrations."""

from __future__ import annotations

import httpx

from app.services.recon.provider_timeouts import DEFAULT_PROVIDER_TIMEOUTS
from app.services.security.pinned_transport import PinnedAsyncHTTPTransport


def create_provider_client(timeout_seconds: float | None = None) -> httpx.AsyncClient:
    """Create the lifespan-managed client used by provider integrations."""
    limits = httpx.Limits(
        max_connections=20,
        max_keepalive_connections=10,
    )

    return httpx.AsyncClient(
        transport=PinnedAsyncHTTPTransport(limits=limits),
        timeout=DEFAULT_PROVIDER_TIMEOUTS.to_httpx_timeout(),
        follow_redirects=False,
        trust_env=False,
    )


__all__ = ["create_provider_client"]
