from sqlalchemy.orm import configure_mappers

from app.db.database import Base
from app.models import (
    ActivityAttachment,
    ActivityComment,
    ActivityLog,
    Club,
    ClubActivity,
    ClubMember,
    User,
)


def test_all_required_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
        "users",
        "clubs",
        "club_members",
        "club_activities",
        "activity_logs",
        "activity_comments",
        "activity_attachments",
    }


def test_required_columns_exist() -> None:
    expected_columns = {
        User.__table__: {
            "id", "email", "password_hash", "full_name", "role", "is_active",
            "created_at", "updated_at",
        },
        Club.__table__: {
            "id", "name", "description", "owner_id", "created_at", "updated_at",
            "is_deleted", "deleted_at",
        },
        ClubMember.__table__: {"club_id", "user_id", "role", "joined_at"},
        ClubActivity.__table__: {
            "id", "club_id", "title", "description", "assignee_id", "status",
            "priority", "due_date", "created_at", "updated_at",
        },
        ActivityLog.__table__: {
            "id", "club_id", "actor_id", "action", "details", "created_at",
        },
        ActivityComment.__table__: {
            "id", "activity_id", "author_id", "content", "created_at",
        },
        ActivityAttachment.__table__: {
            "id", "activity_id", "uploaded_by_id", "original_filename",
            "stored_filename", "file_path", "content_type", "size_bytes",
            "created_at",
        },
    }
    for table, columns in expected_columns.items():
        assert set(table.columns.keys()) == columns


def test_primary_and_foreign_keys_match_specification() -> None:
    assert [column.name for column in User.__table__.primary_key.columns] == ["id"]
    assert [column.name for column in Club.__table__.primary_key.columns] == ["id"]
    assert set(column.name for column in ClubMember.__table__.primary_key.columns) == {
        "club_id", "user_id"
    }
    assert [column.name for column in ActivityComment.__table__.primary_key.columns] == ["id"]
    assert [column.name for column in ActivityAttachment.__table__.primary_key.columns] == ["id"]

    foreign_key_targets = {
        foreign_key.target_fullname
        for table in (
            Club.__table__, ClubMember.__table__, ClubActivity.__table__,
            ActivityComment.__table__, ActivityAttachment.__table__,
        )
        for foreign_key in table.foreign_keys
    }
    assert foreign_key_targets == {
        "users.id",
        "clubs.id",
        "club_activities.id",
    }


def test_sqlalchemy_relationships_can_be_configured() -> None:
    configure_mappers()
    assert {relationship.key for relationship in User.__mapper__.relationships} == {
        "owned_clubs", "club_memberships", "assigned_activities"
    }
    assert {relationship.key for relationship in Club.__mapper__.relationships} == {
        "owner", "members", "activities", "logs"
    }
    assert {relationship.key for relationship in ClubActivity.__mapper__.relationships} == {
        "club", "assignee", "comments", "attachments"
    }
