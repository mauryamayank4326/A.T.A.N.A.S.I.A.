"""Tests for standardized API error responses."""

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from app.core.observability import RequestIdMiddleware
from app.exceptions import APIError
from app.handlers import (
    api_error_handler,
    outbound_policy_error_handler,
    unexpected_error_handler,
    validation_error_handler,
)
from app.services.security.dns_validation import DNSValidationError
from app.services.security.outbound_policy import OutboundPolicyError


def create_test_application() -> FastAPI:
    """Build an isolated app for testing exception contracts."""
    application = FastAPI()

    application.add_exception_handler(APIError, api_error_handler)
    application.add_exception_handler(
        OutboundPolicyError,
        outbound_policy_error_handler,
    )
    application.add_exception_handler(
        RequestValidationError,
        validation_error_handler,
    )
    application.add_exception_handler(
        Exception,
        unexpected_error_handler,
    )
    application.add_middleware(RequestIdMiddleware)

    @application.get("/expected-error")
    async def expected_error() -> None:
        raise APIError(
            code="RESOURCE_NOT_FOUND",
            message="The requested resource was not found.",
            status_code=404,
        )

    @application.get("/unexpected-error")
    async def unexpected_error() -> None:
        raise httpx.ConnectError("socket error for 10.0.0.1 must not be exposed")

    @application.get("/outbound-policy-error")
    async def outbound_policy_error() -> None:
        raise DNSValidationError("private address 10.0.0.1 and resolver detail")

    @application.get("/items/{item_id}")
    async def get_item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    return application


def test_application_error_uses_standard_envelope() -> None:
    """Expected application errors should follow the public contract."""
    client = TestClient(create_test_application())

    response = client.get("/expected-error")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "RESOURCE_NOT_FOUND",
            "message": "The requested resource was not found.",
            "details": [],
        }
    }


def test_validation_error_does_not_expose_input_value() -> None:
    """Validation responses should not echo untrusted input."""
    client = TestClient(create_test_application())

    response = client.get("/items/not-a-number")

    assert response.status_code == 422
    body = response.json()

    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Request validation failed."
    assert body["error"]["details"]
    assert "not-a-number" not in response.text


def test_unexpected_error_hides_internal_exception(caplog) -> None:
    """Unexpected exception details must remain server-side."""
    client = TestClient(
        create_test_application(),
        raise_server_exceptions=False,
    )

    request_id = "f5dd3c90-6922-40a4-b7e8-66caea977ac2"
    response = client.get(
        "/unexpected-error",
        headers={"X-Request-ID": request_id},
    )

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred.",
            "details": [],
        }
    }
    assert "10.0.0.1" not in response.text
    assert "socket error" not in response.text
    assert "10.0.0.1" not in caplog.text
    assert "socket error" not in caplog.text
    record = next(
        record
        for record in caplog.records
        if record.getMessage() == "Unhandled application exception"
    )
    assert record.error_type == "ConnectError"
    assert record.request_id == request_id


def test_outbound_policy_error_is_safe_for_client_and_logs(caplog) -> None:
    client = TestClient(create_test_application(), raise_server_exceptions=False)
    request_id = "5feaa6a9-a0af-49bb-b21f-50f89109ef50"

    response = client.get(
        "/outbound-policy-error",
        headers={"X-Request-ID": request_id},
    )

    assert response.status_code == 400
    assert response.json() == {
        "error": {
            "code": "OUTBOUND_DESTINATION_REJECTED",
            "message": "The requested outbound destination is not permitted.",
            "details": [],
        }
    }
    assert "10.0.0.1" not in response.text
    assert "resolver detail" not in caplog.text
    record = next(
        record
        for record in caplog.records
        if record.getMessage() == "Outbound destination rejected"
    )
    assert record.error_type == "DNSValidationError"
    assert record.request_id == request_id
