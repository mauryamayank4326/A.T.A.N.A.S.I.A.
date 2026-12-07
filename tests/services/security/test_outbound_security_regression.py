
import pytest

from app.services.security.outbound_policy import (
    OutboundPolicyError,
    validate_outbound_url,
    validate_redirect_url,
)


def test_approved_provider_host_is_accepted():
    result = validate_outbound_url(
        "https://api.shodan.io/shodan/host/search",
        allowed_hosts={"api.shodan.io"},
    )

    assert result is not None


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "http://127.0.0.1/",
        "http://192.168.1.1/",
        "file:///etc/passwd",
    ],
)
def test_unsafe_outbound_urls_are_rejected(url):
    with pytest.raises(OutboundPolicyError):
        validate_outbound_url(url)


def test_redirect_to_unapproved_host_is_rejected():
    with pytest.raises(OutboundPolicyError):
        validate_redirect_url(
            "https://api.shodan.io/",
            "http://127.0.0.1/",
            allowed_hosts={"api.shodan.io"},
        )
