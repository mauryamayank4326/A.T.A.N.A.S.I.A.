
import pytest

from app.services.security.outbound_policy import (
    OutboundPolicyError,
    validate_outbound_url,
    validate_redirect_url,
)


def test_accepts_allowlisted_provider():
    result = validate_outbound_url(
        "https://api.shodan.io/shodan/host/search",
        allowed_hosts={"api.shodan.io"},
    )

    assert result.startswith("https://api.shodan.io/")


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "ftp://example.com",
        "http://localhost/",
        "http://127.0.0.1/",
        "http://10.0.0.1/",
        "http://169.254.169.254/",
        "http://user:pass@example.com/",
        "https://example.com/#fragment",
    ],
)
def test_rejects_prohibited_destinations(url):
    with pytest.raises(OutboundPolicyError):
        validate_outbound_url(url)


def test_rejects_hostname_outside_allowlist():
    with pytest.raises(OutboundPolicyError):
        validate_outbound_url(
            "https://api.shodan.io.example.attacker.test/",
            allowed_hosts={"api.shodan.io"},
        )


def test_accepts_relative_redirect_to_same_provider():
    result = validate_redirect_url(
        "https://api.shodan.io/old",
        "/new",
        allowed_hosts={"api.shodan.io"},
    )

    assert result == "https://api.shodan.io/new"


def test_rejects_redirect_to_localhost():
    with pytest.raises(OutboundPolicyError):
        validate_redirect_url(
            "https://api.shodan.io/old",
            "http://127.0.0.1/",
            allowed_hosts={"api.shodan.io"},
        )


def test_rejects_redirect_to_another_host():
    with pytest.raises(OutboundPolicyError):
        validate_redirect_url(
            "https://api.shodan.io/old",
            "https://attacker.test/",
            allowed_hosts={"api.shodan.io"},
        )
