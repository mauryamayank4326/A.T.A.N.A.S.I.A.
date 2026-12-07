
import pytest

from app.core.validation import (
    InputValidationError,
    normalize_domain,
    validate_port,
    validate_port_list,
)


@pytest.mark.parametrize(
    "domain",
    [
        "localhost",
        "127.0.0.1",
        "-bad.example",
        "bad..example",
        "invalid domain",
    ],
)
def test_unsafe_domains_are_rejected(domain):
    with pytest.raises(InputValidationError):
        normalize_domain(domain)


@pytest.mark.parametrize(
    "port",
    [0, -1, 65536, True],
)
def test_invalid_ports_are_rejected(port):
    with pytest.raises(InputValidationError):
        validate_port(port)


def test_port_list_deduplicates_preserving_order():
    assert validate_port_list([80, 443, 80]) == [80, 443]


def test_port_list_rejects_excessive_input():
    with pytest.raises(InputValidationError):
        validate_port_list(list(range(1, 300)))
