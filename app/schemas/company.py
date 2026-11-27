from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Company name must not be blank")
        return value


class CompanyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime
    updated_at: datetime


class CompanyMembershipRead(BaseModel):
    company: CompanyRead
    role: str


class MemberRole(StrEnum):
    admin = "admin"
    member = "member"


class MemberCreate(BaseModel):
    email: EmailStr
    role: MemberRole = MemberRole.member


class MemberRead(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    role: MemberRole
    created_at: datetime
