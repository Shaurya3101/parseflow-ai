# schemas.py
from __future__ import annotations
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_orm_config = ConfigDict(from_attributes=True)


# ── User Schemas ──────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    api_key: str = Field(..., min_length=32)


class UserResponse(BaseModel):
    model_config = _orm_config
    id: UUID
    email: EmailStr
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ── Job Schemas ───────────────────────────────────────────────────────────────

class JobCreate(BaseModel):
    document_type: str | None = Field(
        default=None,
        max_length=100,
        examples=["invoice", "contract", "passport"],
    )


class JobStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|processing|completed|failed)$")
    document_type: str | None = None
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    extracted_fields: dict[str, Any] | None = None
    page_count: int | None = Field(default=None, ge=1)
    processing_time_ms: int | None = Field(default=None, ge=0)
    error: str | None = None

    @field_validator("confidence")
    @classmethod
    def round_confidence(cls, v: float | None) -> float | None:
        return round(v, 4) if v is not None else v


class JobResponse(BaseModel):
    model_config = _orm_config
    id: UUID
    user_id: UUID
    status: str
    document_type: str | None
    confidence: float | None
    extracted_fields: dict[str, Any] | None
    page_count: int | None
    processing_time_ms: int | None
    error: str | None
    file_name: str | None
    file_mime_type: str | None
    created_at: datetime
    updated_at: datetime


class JobListResponse(BaseModel):
    model_config = _orm_config
    items: list[JobResponse]
    total: int
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)
    has_next: bool


# ── Generic Responses ─────────────────────────────────────────────────────────

class SuccessResponse(BaseModel):
    success: bool = True
    message: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail