from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.database import Base, get_db
from app.main import app
from app.models import ActivityLog, Club, ClubMember, ClubMemberRole
from app.services.rate_limit import login_rate_limiter


@pytest.fixture()
def club_context() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    def override_get_db() -> Generator[Session, None, None]:
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    login_rate_limiter.clear()
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client, testing_session
    app.dependency_overrides.clear()
    login_rate_limiter.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def create_user(client: TestClient, email: str, full_name: str) -> tuple[int, str]:
    password = "Password123"
    response = client.post(
        "/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert response.status_code == 201
    login = client.post("/auth/login", data={"username": email, "password": password})
    assert login.status_code == 200
    return response.json()["data"]["id"], login.json()["data"]["access_token"]


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_club(client: TestClient, token: str, name: str = "CLB Công nghệ") -> dict:
    response = client.post(
        "/clubs",
        json={"name": name, "description": "Câu lạc bộ mẫu"},
        headers=bearer(token),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def test_create_club_auto_adds_owner_and_lists_only_my_clubs(club_context) -> None:
    client, testing_session = club_context
    owner_id, owner_token = create_user(client, "owner@example.com", "Club Owner")
    _, outsider_token = create_user(client, "outsider@example.com", "Outsider")
    club = create_club(client, owner_token)

    assert club["owner_id"] == owner_id
    assert club["is_deleted"] is False
    created_response = client.get(f"/clubs/{club['id']}", headers=bearer(owner_token)).json()
    assert set(created_response) == {"success", "status_code", "message", "data", "errors", "timestamp"}
    assert client.get("/clubs?search=công", headers=bearer(owner_token)).json()["data"][0]["id"] == club["id"]
    assert client.get("/clubs", headers=bearer(outsider_token)).json()["data"] == []

    with testing_session() as db:
        membership = db.get(ClubMember, (club["id"], owner_id))
        assert membership is not None
        assert membership.role == ClubMemberRole.OWNER
        assert db.scalar(select(ActivityLog).where(ActivityLog.action == "CLUB_CREATED")) is not None


def test_member_management_and_permissions(club_context) -> None:
    client, _ = club_context
    owner_id, owner_token = create_user(client, "owner@example.com", "Club Owner")
    member_id, member_token = create_user(client, "member@example.com", "Club Member")
    _, outsider_token = create_user(client, "outsider@example.com", "Outsider")
    club_id = create_club(client, owner_token)["id"]

    added = client.post(
        f"/clubs/{club_id}/members",
        json={"user_id": member_id},
        headers=bearer(owner_token),
    )
    assert added.status_code == 201
    assert added.json()["data"]["role"] == "MEMBER"

    duplicate = client.post(
        f"/clubs/{club_id}/members",
        json={"user_id": member_id},
        headers=bearer(owner_token),
    )
    assert duplicate.status_code == 400

    members = client.get(f"/clubs/{club_id}/members", headers=bearer(member_token))
    assert members.status_code == 200
    assert {item["user_id"] for item in members.json()["data"]} == {owner_id, member_id}
    assert client.get(f"/clubs/{club_id}", headers=bearer(outsider_token)).status_code == 403
    assert client.patch(
        f"/clubs/{club_id}", json={"name": "Không được sửa"}, headers=bearer(member_token)
    ).status_code == 403

    cannot_remove_owner = client.delete(
        f"/clubs/{club_id}/members/{owner_id}", headers=bearer(owner_token)
    )
    assert cannot_remove_owner.status_code == 400
    assert client.delete(
        f"/clubs/{club_id}/members/{member_id}", headers=bearer(owner_token)
    ).status_code == 204
    assert client.get(f"/clubs/{club_id}", headers=bearer(member_token)).status_code == 403


def test_update_and_soft_delete_club_write_logs(club_context) -> None:
    client, testing_session = club_context
    owner_id, token = create_user(client, "owner@example.com", "Club Owner")
    club_id = create_club(client, token)["id"]

    updated = client.patch(
        f"/clubs/{club_id}",
        json={"name": "CLB Lập trình"},
        headers=bearer(token),
    )
    assert updated.status_code == 200
    assert updated.json()["data"]["name"] == "CLB Lập trình"
    replaced = client.put(
        f"/clubs/{club_id}",
        json={"name": "CLB Phần mềm", "description": "Mô tả mới"},
        headers=bearer(token),
    )
    assert replaced.status_code == 200
    assert replaced.json()["data"]["name"] == "CLB Phần mềm"
    assert client.delete(f"/clubs/{club_id}", headers=bearer(token)).status_code == 204
    assert client.get("/clubs", headers=bearer(token)).json()["data"] == []
    assert client.get(f"/clubs/{club_id}", headers=bearer(token)).status_code == 404

    with testing_session() as db:
        club = db.get(Club, club_id)
        assert club is not None and club.is_deleted and club.deleted_at is not None
        actions = list(
            db.scalars(
                select(ActivityLog.action)
                .where(ActivityLog.club_id == club_id, ActivityLog.actor_id == owner_id)
                .order_by(ActivityLog.id)
            )
        )
        assert actions == ["CLUB_CREATED", "CLUB_UPDATED", "CLUB_UPDATED", "CLUB_DELETED"]


def test_club_validation_and_missing_user(club_context) -> None:
    client, _ = club_context
    _, token = create_user(client, "owner@example.com", "Club Owner")
    invalid = client.post("/clubs", json={"name": "   "}, headers=bearer(token))
    assert invalid.status_code == 422
    club_id = create_club(client, token)["id"]
    null_name = client.patch(
        f"/clubs/{club_id}", json={"name": None}, headers=bearer(token)
    )
    assert null_name.status_code == 422
    missing_user = client.post(
        f"/clubs/{club_id}/members",
        json={"user_id": 99999},
        headers=bearer(token),
    )
    assert missing_user.status_code == 404
