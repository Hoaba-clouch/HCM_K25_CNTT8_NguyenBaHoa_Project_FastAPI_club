from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.club import ClubMemberRole


class ClubBase(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Tên câu lạc bộ không được để trống")
        return normalized


class ClubCreate(ClubBase):
    pass


class ClubUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Tên câu lạc bộ không được là null")
        normalized = value.strip()
        if not normalized:
            raise ValueError("Tên câu lạc bộ không được để trống")
        return normalized


class ClubResponse(ClubBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime
    is_deleted: bool


class ClubMemberBase(BaseModel):
    user_id: int = Field(gt=0)
    role: ClubMemberRole = ClubMemberRole.MEMBER


class ClubMemberCreate(BaseModel):
    user_id: int = Field(gt=0)


class ClubMemberUpdate(BaseModel):
    role: ClubMemberRole


class ClubMemberResponse(ClubMemberBase):
    model_config = ConfigDict(from_attributes=True)

    club_id: int
    joined_at: datetime
