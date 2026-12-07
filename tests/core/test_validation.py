import pytest

from app.core.validation import (
    InputValidationError,
    escape_like_pattern,
    normalize_domain,
    validate_bounded_integer,
    validate_port,
    validate_port_list,
    validate_search_text,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("example.com", "example.com"),
        ("EXAMPLE.COM", "example.com"),
        ("example.com.", "example.com"),
        (" sub.example.com ", "sub.example.com"),
    ],
)
def test_normalize_domain(value, expected):
    assert normalize_domain(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "",
        "localhost",
        "127.0.0.1",
        "example..com",
        "-example.com",
        "example-.com",
        "example.com/path",
        "example.com\n",
    ],
)
def test_reject_invalid_domains(value):
    with pytest.raises(InputValidationError):
        normalize_domain(value)


@pytest.mark.parametrize("port", [1, 22, 80, 443, 65535])
def test_valid_ports(port):
    assert validate_port(port) == port


@pytest.mark.parametrize("port", [0, 65536, -1, True, "443", 22.5])
def test_invalid_ports(port):
    with pytest.raises(InputValidationError):
        validate_port(port)


def test_port_list_deduplicates_preserving_order():
    assert validate_port_list([80, 443, 80, 22]) == [80, 443, 22]


def test_port_list_enforces_maximum():
    with pytest.raises(InputValidationError):
        validate_port_list([80, 443, 22], max_ports=2)


def test_search_text_is_trimmed():
    assert validate_search_text("  example  ") == "example"


def test_search_text_rejects_excessive_length():
    with pytest.raises(InputValidationError):
        validate_search_text("x" * 201)


def test_like_pattern_escapes_wildcards():
    assert escape_like_pattern(r"a%_b\c") == r"a\%\_b\\c"


def test_bounded_integer_rejects_boolean():
    with pytest.raises(InputValidationError):
        validate_bounded_integer(
            True,
            minimum=1,
            maximum=100,
            field_name="limit",
        )
