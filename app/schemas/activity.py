from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.activity import ActivityPriority, ActivityStatus


class ActivityBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    assignee_id: int | None = Field(default=None, gt=0)
    status: ActivityStatus = ActivityStatus.TODO
    priority: ActivityPriority = ActivityPriority.MEDIUM
    due_date: datetime | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Tiêu đề hoạt động không được để trống")
        return normalized


class ActivityCreate(ActivityBase):
    pass


class ActivityUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=10000)
    assignee_id: int | None = Field(default=None, gt=0)
    status: ActivityStatus | None = None
    priority: ActivityPriority | None = None
    due_date: datetime | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            raise ValueError("Tiêu đề hoạt động không được là null")
        normalized = value.strip()
        if not normalized:
            raise ValueError("Tiêu đề hoạt động không được để trống")
        return normalized

    @field_validator("status", "priority")
    @classmethod
    def required_enum_cannot_be_null(cls, value):
        if value is None:
            raise ValueError("Trạng thái và độ ưu tiên không được là null")
        return value


class ActivityResponse(ActivityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    created_at: datetime
    updated_at: datetime
