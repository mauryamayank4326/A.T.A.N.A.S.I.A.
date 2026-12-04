import csv
import io

import pytest

from app.services.exports.csv_export import (
    sanitize_csv_value,
    serialize_csv,
)


@pytest.mark.parametrize(
    "value",
    [
        "=1+1",
        "+SUM(A1:A2)",
        "-1+2",
        "@SUM(A1:A2)",
        "\tmalicious",
        "\rmalicious",
    ],
)
def test_sanitize_csv_value_prefixes_formula_values(value):
    assert sanitize_csv_value(value).startswith("'")


def test_sanitize_csv_value_preserves_normal_values():
    assert sanitize_csv_value("example.com") == "example.com"


def test_sanitize_csv_value_handles_none():
    assert sanitize_csv_value(None) == ""


def test_serialize_csv_produces_utf8_bom():
    content = serialize_csv(
        headers=("domain", "status"),
        rows=[("example.com", "discovered")],
    )

    assert content.startswith(b"\xef\xbb\xbf")


def test_serialize_csv_preserves_columns():
    content = serialize_csv(
        headers=("domain", "status"),
        rows=[("example.com", "discovered")],
    )

    text = content.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))

    assert next(reader) == ["domain", "status"]
    assert next(reader) == ["example.com", "discovered"]


def test_serialize_csv_handles_commas_and_quotes():
    content = serialize_csv(
        headers=("source",),
        rows=[('https://example.com/path?a="b",c',)],
    )

    text = content.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))

    next(reader)
    assert next(reader) == ['https://example.com/path?a="b",c']
