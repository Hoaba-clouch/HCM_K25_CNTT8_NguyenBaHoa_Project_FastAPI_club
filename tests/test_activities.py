from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app
from app.services.rate_limit import login_rate_limiter


@pytest.fixture()
def activity_context() -> Generator[tuple[TestClient, dict[str, int | str]], None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    def override_get_db():
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    login_rate_limiter.clear()
    with TestClient(app, raise_server_exceptions=False) as client:
        users: dict[str, int | str] = {}
        for name in ("owner", "assignee", "member", "outsider"):
            email = f"{name}@example.com"
            registered = client.post(
                "/auth/register",
                json={
                    "email": email,
                    "password": "Password123",
                    "full_name": name.title(),
                },
            )
            users[f"{name}_id"] = registered.json()["data"]["id"]
            logged_in = client.post(
                "/auth/login",
                data={"username": email, "password": "Password123"},
            )
            users[f"{name}_token"] = logged_in.json()["data"]["access_token"]

        owner_headers = bearer(str(users["owner_token"]))
        club = client.post(
            "/clubs",
            json={"name": "CLB Tiết 4", "description": "Test hoạt động"},
            headers=owner_headers,
        ).json()["data"]
        users["club_id"] = club["id"]
        for name in ("assignee", "member"):
            response = client.post(
                f"/clubs/{club['id']}/members",
                json={"user_id": users[f"{name}_id"]},
                headers=owner_headers,
            )
            assert response.status_code == 201
        yield client, users

    app.dependency_overrides.clear()
    login_rate_limiter.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_activity(
    client: TestClient,
    club_id: int,
    token: str,
    title: str = "Tổ chức workshop",
    **overrides,
) -> dict:
    payload = {
        "title": title,
        "description": "Chuẩn bị nội dung",
        "status": "TODO",
        "priority": "MEDIUM",
        **overrides,
    }
    response = client.post(
        f"/clubs/{club_id}/activities",
        json=payload,
        headers=bearer(token),
    )
    assert response.status_code == 201, response.text
    assert set(response.json()) == {
        "success",
        "status_code",
        "message",
        "data",
        "errors",
        "timestamp",
    }
    return response.json()["data"]


def test_member_can_create_list_and_view_but_outsider_cannot(activity_context) -> None:
    client, data = activity_context
    club_id = int(data["club_id"])
    activity = create_activity(
        client,
        club_id,
        str(data["member_token"]),
        assignee_id=int(data["assignee_id"]),
        priority="HIGH",
        due_date="2026-09-10T08:00:00",
    )

    listed = client.get(
        f"/clubs/{club_id}/activities",
        headers=bearer(str(data["assignee_token"])),
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["data"]] == [activity["id"]]

    detail = client.get(
        f"/activities/{activity['id']}",
        headers=bearer(str(data["member_token"])),
    )
    assert detail.status_code == 200
    assert detail.json()["data"]["club_id"] == club_id

    assert client.get(
        f"/clubs/{club_id}/activities",
        headers=bearer(str(data["outsider_token"])),
    ).status_code == 403
    assert client.get(
        f"/activities/{activity['id']}",
        headers=bearer(str(data["outsider_token"])),
    ).status_code == 403


def test_assignee_must_be_an_active_club_member(activity_context) -> None:
    client, data = activity_context
    response = client.post(
        f"/clubs/{data['club_id']}/activities",
        json={
            "title": "Giao sai người",
            "assignee_id": data["outsider_id"],
            "priority": "LOW",
        },
        headers=bearer(str(data["owner_token"])),
    )
    assert response.status_code == 400
    assert response.json()["message"] == "Người được giao phải là thành viên câu lạc bộ"


def test_patch_updates_only_sent_fields_and_enforces_permission_matrix(activity_context) -> None:
    client, data = activity_context
    activity = create_activity(
        client,
        int(data["club_id"]),
        str(data["owner_token"]),
        assignee_id=int(data["assignee_id"]),
    )

    changed_status = client.patch(
        f"/activities/{activity['id']}",
        json={"status": "IN_PROGRESS"},
        headers=bearer(str(data["assignee_token"])),
    )
    assert changed_status.status_code == 200
    result = changed_status.json()["data"]
    assert result["status"] == "IN_PROGRESS"
    assert result["title"] == activity["title"]
    assert result["priority"] == activity["priority"]

    assignee_cannot_edit_title = client.patch(
        f"/activities/{activity['id']}",
        json={"title": "Tự đổi tiêu đề"},
        headers=bearer(str(data["assignee_token"])),
    )
    assert assignee_cannot_edit_title.status_code == 403

    ordinary_member = client.patch(
        f"/activities/{activity['id']}",
        json={"status": "DONE"},
        headers=bearer(str(data["member_token"])),
    )
    assert ordinary_member.status_code == 403

    owner_update = client.patch(
        f"/activities/{activity['id']}",
        json={"title": "Workshop FastAPI", "priority": "HIGH", "assignee_id": None},
        headers=bearer(str(data["owner_token"])),
    )
    assert owner_update.status_code == 200
    assert owner_update.json()["data"]["assignee_id"] is None


def test_combined_filter_search_pagination_and_sort(activity_context) -> None:
    client, data = activity_context
    club_id = int(data["club_id"])
    token = str(data["owner_token"])
    assignee_id = int(data["assignee_id"])
    create_activity(
        client,
        club_id,
        token,
        title="Workshop Python",
        assignee_id=assignee_id,
        status="TODO",
        priority="HIGH",
        due_date="2026-09-12T08:00:00",
    )
    expected = create_activity(
        client,
        club_id,
        token,
        title="Workshop FastAPI",
        assignee_id=assignee_id,
        status="TODO",
        priority="HIGH",
        due_date="2026-09-10T08:00:00",
    )
    create_activity(
        client,
        club_id,
        token,
        title="Biểu diễn âm nhạc",
        status="DONE",
        priority="LOW",
    )

    response = client.get(
        f"/clubs/{club_id}/activities",
        params={
            "status": "TODO",
            "priority": "HIGH",
            "assignee_id": assignee_id,
            "search": "FastAPI",
            "limit": 1,
            "offset": 0,
            "sort_by": "due_date",
            "sort_order": "asc",
        },
        headers=bearer(token),
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]] == [expected["id"]]


def test_workflow_validation_and_only_owner_can_delete(activity_context) -> None:
    client, data = activity_context
    club_id = int(data["club_id"])
    activity = create_activity(
        client,
        club_id,
        str(data["owner_token"]),
        assignee_id=int(data["assignee_id"]),
    )

    invalid_status = client.patch(
        f"/activities/{activity['id']}",
        json={"status": "STARTED"},
        headers=bearer(str(data["owner_token"])),
    )
    assert invalid_status.status_code == 422
    for field in ("title", "status", "priority"):
        null_required_field = client.patch(
            f"/activities/{activity['id']}",
            json={field: None},
            headers=bearer(str(data["owner_token"])),
        )
        assert null_required_field.status_code == 422
        assert null_required_field.json()["status_code"] == 422

    blank_title = client.post(
        f"/clubs/{club_id}/activities",
        json={"title": "   ", "priority": "MEDIUM"},
        headers=bearer(str(data["member_token"])),
    )
    assert blank_title.status_code == 422

    denied = client.delete(
        f"/activities/{activity['id']}",
        headers=bearer(str(data["assignee_token"])),
    )
    assert denied.status_code == 403
    deleted = client.delete(
        f"/activities/{activity['id']}",
        headers=bearer(str(data["owner_token"])),
    )
    assert deleted.status_code == 204
    assert deleted.content == b""
    assert client.get(
        f"/activities/{activity['id']}",
        headers=bearer(str(data["owner_token"])),
    ).status_code == 404

def test_members_can_create_and_view_comments_but_outsider_cannot(activity_context) -> None:
    client, data = activity_context
    activity = create_activity(
        client,
        int(data["club_id"]),
        str(data["owner_token"]),
    )

    created = client.post(
        f"/activities/{activity['id']}/comments",
        json={"content": "  Cần chuẩn bị máy chiếu  "},
        headers=bearer(str(data["member_token"])),
    )
    assert created.status_code == 201
    assert created.json()["data"]["content"] == "Cần chuẩn bị máy chiếu"
    assert created.json()["data"]["author_id"] == data["member_id"]

    listed = client.get(
        f"/activities/{activity['id']}/comments",
        headers=bearer(str(data["owner_token"])),
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["data"]] == [
        created.json()["data"]["id"]
    ]

    forbidden = client.get(
        f"/activities/{activity['id']}/comments",
        headers=bearer(str(data["outsider_token"])),
    )
    assert forbidden.status_code == 403
    blank = client.post(
        f"/activities/{activity['id']}/comments",
        json={"content": "   "},
        headers=bearer(str(data["member_token"])),
    )
    assert blank.status_code == 422


def test_member_can_upload_and_list_safe_attachment(
    activity_context,
    tmp_path,
    monkeypatch,
) -> None:
    client, data = activity_context
    monkeypatch.setattr(settings, "attachment_upload_dir", str(tmp_path / "uploads"))
    activity = create_activity(
        client,
        int(data["club_id"]),
        str(data["owner_token"]),
    )

    uploaded = client.post(
        f"/activities/{activity['id']}/attachments",
        files={"file": ("../../evidence.png", b"png-content", "image/png")},
        headers=bearer(str(data["member_token"])),
    )
    assert uploaded.status_code == 201, uploaded.text
    attachment = uploaded.json()["data"]
    assert attachment["original_filename"] == "evidence.png"
    assert attachment["content_type"] == "image/png"
    assert attachment["size_bytes"] == len(b"png-content")
    assert Path(attachment["file_path"]).is_file()

    listed = client.get(
        f"/activities/{activity['id']}/attachments",
        headers=bearer(str(data["owner_token"])),
    )
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["data"]] == [attachment["id"]]

    forbidden = client.post(
        f"/activities/{activity['id']}/attachments",
        files={"file": ("outsider.pdf", b"pdf", "application/pdf")},
        headers=bearer(str(data["outsider_token"])),
    )
    assert forbidden.status_code == 403


def test_attachment_rejects_invalid_type_mime_empty_and_oversized_file(
    activity_context,
    tmp_path,
    monkeypatch,
) -> None:
    client, data = activity_context
    monkeypatch.setattr(settings, "attachment_upload_dir", str(tmp_path / "uploads"))
    activity = create_activity(
        client,
        int(data["club_id"]),
        str(data["owner_token"]),
    )
    url = f"/activities/{activity['id']}/attachments"
    headers = bearer(str(data["member_token"]))

    invalid_extension = client.post(
        url,
        files={"file": ("script.exe", b"binary", "application/octet-stream")},
        headers=headers,
    )
    assert invalid_extension.status_code == 400

    mismatched_mime = client.post(
        url,
        files={"file": ("evidence.png", b"data", "application/pdf")},
        headers=headers,
    )
    assert mismatched_mime.status_code == 400

    empty = client.post(
        url,
        files={"file": ("empty.pdf", b"", "application/pdf")},
        headers=headers,
    )
    assert empty.status_code == 400

    monkeypatch.setattr(settings, "max_attachment_size_bytes", 4)
    oversized = client.post(
        url,
        files={"file": ("large.pdf", b"12345", "application/pdf")},
        headers=headers,
    )
    assert oversized.status_code == 413
