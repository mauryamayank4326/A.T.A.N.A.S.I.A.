"""Shared HTTPX client configuration for fixed provider integrations."""

from __future__ import annotations

import httpx

from app.services.security.pinned_transport import PinnedAsyncHTTPTransport


def create_provider_client(timeout_seconds: float) -> httpx.AsyncClient:
    """Create the lifespan-managed client used by provider integrations."""
    limits = httpx.Limits(
        max_connections=20,
        max_keepalive_connections=10,
    )

    return httpx.AsyncClient(
        transport=PinnedAsyncHTTPTransport(limits=limits),
        timeout=httpx.Timeout(
            timeout_seconds,
            connect=min(3.0, timeout_seconds),
        ),
        follow_redirects=False,
        trust_env=False,
    )


__all__ = ["create_provider_client"]