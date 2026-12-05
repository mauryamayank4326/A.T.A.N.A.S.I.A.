"""Pydantic schemas for reconnaissance targets."""

from typing import Annotated
from uuid import UUID

from pydantic import Field, field_validator

from app.core.validation import normalize_domain
from app.schemas.common import ORMReadSchema, RequestSchema


class TargetCreate(RequestSchema):
    """Validate a new reconnaissance target."""

    domain: Annotated[
        str,
        Field(
            min_length=3,
            max_length=253,
            description="DNS domain to investigate.",
            examples=["example.com"],
        ),
    ]

    @field_validator("domain")
    @classmethod
    def validate_domain(cls, value: str) -> str:
        """Normalize and validate a DNS domain."""
        return normalize_domain(value)


class TargetRead(ORMReadSchema):
    """Serialize a persisted reconnaissance target."""

    id: str
    domain: str

    @field_validator("id", mode="before")
    @classmethod
    def serialize_id(cls, value: UUID | str) -> str:
        """Convert the ORM UUID identifier to its API string form."""
        return str(value)
