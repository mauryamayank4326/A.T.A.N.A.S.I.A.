import pytest

from app.core.validation import InputValidationError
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
        "http://169.254.169.254/",
        "http://user:password@example.com/",
        "https://example.com/#fragment",
        "https://example.com:invalid/",
        "",
    ],
)
def test_rejects_unsafe_url_structures(url):
    with pytest.raises(InputValidationError):
        validate_http_url(url)