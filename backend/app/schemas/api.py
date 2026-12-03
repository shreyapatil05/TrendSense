from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    industry: Literal["Fashion", "Beauty"]


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    industry: Literal["Fashion", "Beauty"]


class PasswordChangeIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=128)


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    industry: str
    model_config = ConfigDict(from_attributes=True)


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class KeywordIn(BaseModel):
    keyword: str = Field(min_length=1, max_length=255)


class BulkKeywordIn(BaseModel):
    keywords: list[str] = Field(min_length=1)


class KeywordOut(BaseModel):
    id: int
    value: str
    industry: str
    is_active: bool
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class RunIn(BaseModel):
    keyword_ids: list[int] = Field(min_length=1)
    analysis_days: int = Field(default=90, ge=30, le=730)
    test_days: int = Field(default=14, ge=2, le=180)
    horizon_days: int = Field(default=2, ge=1, le=90)


class RunOut(BaseModel):
    id: int
    industry: str
    status: str
    overall_decision: str | None
    analysis_days: int
    test_days: int
    horizon_days: int
    keyword_snapshot: list[str]
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    model_config = ConfigDict(from_attributes=True)


class ResultOut(BaseModel):
    id: int
    keyword: str
    direction: str
    decision: str | None
    result: dict[str, Any]
    model_config = ConfigDict(from_attributes=True)
