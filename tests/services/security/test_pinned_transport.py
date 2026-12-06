import httpx
import pytest

from app.services.security.dns_validation import ValidatedDNSResult
from app.services.security.pinned_transport import (
    PinnedAsyncHTTPTransport,
    create_safe_async_client,
)


class FakeAsyncStream:
    def __init__(self, response):
        self.response = response
        self.tls_server_name = None

    async def read(self, max_bytes, timeout=None):
        chunk = self.response[:max_bytes]
        self.response = self.response[max_bytes:]
        return chunk

    async def write(self, buffer, timeout=None):
        return None

    async def aclose(self):
        return None

    async def start_tls(self, ssl_context, server_hostname=None, timeout=None):
        self.tls_server_name = server_hostname
        return self

    def get_extra_info(self, info):
        return None


class FakeAsyncBackend:
    def __init__(self):
        self.connected_hosts = []
        self.streams = []
        self.responses = [
            b"HTTP/1.1 302 Found\r\n"
            b"Location: https://second.example/path\r\n"
            b"Content-Length: 0\r\nConnection: close\r\n\r\n",
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Length: 2\r\nConnection: close\r\n\r\nok",
        ]

    async def connect_tcp(self, host, port, **kwargs):
        self.connected_hosts.append((host, port))
        stream = FakeAsyncStream(self.responses.pop(0))
        self.streams.append(stream)
        return stream

    async def connect_unix_socket(self, path, **kwargs):
        raise AssertionError("Unix sockets are not expected for URL requests")

    async def sleep(self, seconds):
        return None


@pytest.mark.asyncio
async def test_safe_client_disables_redirects_and_environment_proxy_configuration():
    async with create_safe_async_client() as client:
        assert client.follow_redirects is False
        assert client._trust_env is False
        assert isinstance(client._transport, PinnedAsyncHTTPTransport)


@pytest.mark.asyncio
async def test_redirect_resolves_each_host_and_pins_tcp_without_changing_tls_name():
    resolutions = []

    async def resolver(hostname):
        resolutions.append((hostname, 443))
        return ValidatedDNSResult(hostname, ("93.184.216.34",))

    backend = FakeAsyncBackend()
    transport = PinnedAsyncHTTPTransport(resolver=resolver)
    transport._pool._network_backend._backend = backend

    async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
        response = await client.get("https://first.example/start")

    assert response.status_code == 200
    assert resolutions == [("first.example", 443), ("second.example", 443)]
    assert backend.connected_hosts == [
        ("93.184.216.34", 443),
        ("93.184.216.34", 443),
    ]
    assert [stream.tls_server_name for stream in backend.streams] == [
        "first.example",
        "second.example",
    ]


@pytest.mark.asyncio
async def test_redirect_to_private_dns_answer_is_rejected_before_connecting():
    resolutions = []

    async def resolver(hostname):
        resolutions.append((hostname, 443))
        if hostname == "second.example":
            return ValidatedDNSResult(hostname, ("10.0.0.1",))
        return ValidatedDNSResult(hostname, ("93.184.216.34",))

    backend = FakeAsyncBackend()
    transport = PinnedAsyncHTTPTransport(resolver=resolver)
    transport._pool._network_backend._backend = backend

    async with httpx.AsyncClient(transport=transport, follow_redirects=True) as client:
        with pytest.raises(httpx.ConnectError):
            await client.get("https://first.example/start")

    assert resolutions == [("first.example", 443), ("second.example", 443)]
    assert backend.connected_hosts == [("93.184.216.34", 443)]