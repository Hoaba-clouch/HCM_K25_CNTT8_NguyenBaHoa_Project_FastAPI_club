from datetime import datetime
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.models import ActivityPriority, ActivityStatus, UserRole
from app.schemas import (
    ActivityCreate,
    ActivityUpdate,
    ClubCreate,
    ClubUpdate,
    UserCreate,
    UserResponse,
)


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (UserCreate, {"email": "user@example.com", "full_name": "   ", "password": "Password123"}),
        (ClubCreate, {"name": "   "}),
        (ActivityCreate, {"title": "   "}),
    ],
)
def test_required_text_cannot_be_only_whitespace(schema, payload) -> None:
    with pytest.raises(ValidationError):
        schema.model_validate(payload)


def test_user_response_never_exposes_password_hash() -> None:
    now = datetime.now()
    model = SimpleNamespace(
        id=1,
        email="user@example.com",
        password_hash="should-not-be-returned",
        full_name="Nguyễn Văn A",
        role=UserRole.USER,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    response = UserResponse.model_validate(model)
    assert "password_hash" not in response.model_dump()


def test_update_schema_preserves_omitted_fields() -> None:
    update = ActivityUpdate(status=ActivityStatus.DONE)
    assert update.model_dump(exclude_unset=True) == {"status": ActivityStatus.DONE}

    club_update = ClubUpdate(description=None)
    assert club_update.model_dump(exclude_unset=True) == {"description": None}


def test_activity_enum_validation() -> None:
    activity = ActivityCreate(title="Workshop", priority=ActivityPriority.HIGH)
    assert activity.status is ActivityStatus.TODO
    assert activity.priority is ActivityPriority.HIGH

    with pytest.raises(ValidationError):
        ActivityCreate(title="Workshop", status="INVALID")
