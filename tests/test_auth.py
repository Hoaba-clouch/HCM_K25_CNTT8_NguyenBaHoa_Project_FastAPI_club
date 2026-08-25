from collections.abc import Generator
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import jwt

from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, verify_password
from app.db.database import Base, get_db
from app.main import app
from app.models.user import User, UserRole
from app.services.rate_limit import login_rate_limiter


@pytest.fixture()
def auth_context() -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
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
    login_rate_limiter.clear()
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def register_user(
    client: TestClient,
    email: str = "student@example.com",
    password: str = "Password123",
    full_name: str = "Nguyễn Văn A",
):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": full_name},
    )


def login_user(client: TestClient, email: str, password: str = "Password123"):
    return client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )


def test_register_hashes_password_and_rejects_duplicate_email(auth_context) -> None:
    client, testing_session = auth_context
    response = register_user(client, email="Student@Example.com")

    assert response.status_code == 201
    assert response.json()["data"]["email"] == "student@example.com"
    assert "password_hash" not in response.json()["data"]

    with testing_session() as db:
        user = db.scalar(select(User).where(User.email == "student@example.com"))
        assert user is not None
        assert user.password_hash != "Password123"
        assert verify_password("Password123", user.password_hash)

    duplicate = register_user(client, email="STUDENT@example.com")
    assert duplicate.status_code == 400
    assert duplicate.json()["message"] == "Email đã được sử dụng"


def test_login_returns_tokens_and_access_token_reads_profile(auth_context) -> None:
    client, _ = auth_context
    user_id = register_user(client).json()["data"]["id"]
    login = login_user(client, "student@example.com")

    assert login.status_code == 200
    login_body = login.json()
    assert set(login_body) == {"success", "status_code", "message", "data", "errors", "timestamp"}
    tokens = login_body["data"]
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"]
    assert tokens["refresh_token"]

    access_payload = jwt.decode(
        tokens["access_token"],
        settings.access_token_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert access_payload["sub"] == str(user_id)
    assert access_payload["email"] == "student@example.com"
    assert access_payload["role"] == "USER"
    assert access_payload["type"] == "access"
    assert "iat" in access_payload

    refresh_payload = jwt.decode(
        tokens["refresh_token"],
        settings.refresh_token_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert refresh_payload == {
        "sub": str(user_id),
        "type": "refresh",
        "exp": refresh_payload["exp"],
    }
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(
            tokens["refresh_token"],
            settings.access_token_secret_key,
            algorithms=[settings.jwt_algorithm],
        )

    profile = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert profile.status_code == 200
    assert profile.json()["data"]["email"] == "student@example.com"
    assert "password_hash" not in profile.json()["data"]


def test_hidden_oauth2_token_endpoint_keeps_swagger_authorize_compatible(auth_context) -> None:
    client, _ = auth_context
    register_user(client)
    response = client.post(
        "/auth/token",
        data={"username": "student@example.com", "password": "Password123"},
    )
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    document = client.get("/openapi.json").json()
    assert "/auth/token" not in document["paths"]
    assert document["components"]["securitySchemes"]["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"] == "/auth/token"


def test_wrong_credentials_and_inactive_account_return_correct_errors(auth_context) -> None:
    client, testing_session = auth_context
    register_user(client)

    wrong_password = login_user(client, "student@example.com", "WrongPassword")
    assert wrong_password.status_code == 401
    assert wrong_password.headers["www-authenticate"] == "Bearer"

    with testing_session() as db:
        user = db.scalar(select(User).where(User.email == "student@example.com"))
        assert user is not None
        user.is_active = False
        db.commit()

    inactive = login_user(client, "student@example.com")
    assert inactive.status_code == 403
    assert inactive.json()["message"] == "Tài khoản đã bị vô hiệu hóa"


def test_invalid_expired_and_wrong_token_type_are_rejected(auth_context) -> None:
    client, _ = auth_context
    user_id = register_user(client).json()["data"]["id"]

    invalid = client.get("/users/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert invalid.status_code == 401
    assert invalid.json()["message"] == "Token không hợp lệ"

    expired_token = jwt.encode(
        {
            "sub": str(user_id),
            "type": "access",
            "iat": 0,
            "exp": 1,
        },
        settings.access_token_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    expired = client.get(
        "/users/me", headers={"Authorization": f"Bearer {expired_token}"}
    )
    assert expired.status_code == 401
    assert expired.json()["message"] == "Token đã hết hạn"

    refresh_as_access = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {create_refresh_token({'sub': str(user_id)})}"},
    )
    assert refresh_as_access.status_code == 401


def test_refresh_rotates_tokens_and_rejects_access_token(auth_context) -> None:
    client, _ = auth_context
    user_id = register_user(client).json()["data"]["id"]

    refreshed = client.post(
        "/auth/refresh",
        json={"refresh_token": create_refresh_token({"sub": str(user_id)})},
    )
    assert refreshed.status_code == 200
    assert refreshed.json()["data"]["access_token"]
    assert refreshed.json()["data"]["refresh_token"]

    wrong_type = client.post(
        "/auth/refresh",
        json={
            "refresh_token": create_access_token(
                {"sub": str(user_id), "email": "user@example.com", "role": "USER"}
            )
        },
    )
    assert wrong_type.status_code == 401


def test_user_cannot_list_users_but_admin_can_search_and_filter(auth_context) -> None:
    client, testing_session = auth_context
    regular_id = register_user(client, email="regular@example.com", full_name="Regular User").json()["data"]["id"]
    admin_id = register_user(client, email="admin@example.com", full_name="Admin User").json()["data"]["id"]
    inactive_id = register_user(
        client,
        email="inactive@example.com",
        full_name="Inactive Student",
    ).json()["data"]["id"]

    with testing_session() as db:
        admin = db.get(User, admin_id)
        regular = db.get(User, regular_id)
        inactive = db.get(User, inactive_id)
        assert admin is not None and regular is not None and inactive is not None
        admin.role = UserRole.ADMIN
        inactive.is_active = False
        db.commit()

    user_token = create_access_token(
        {"sub": str(regular_id), "email": "regular@example.com", "role": "USER"}
    )
    forbidden = client.get(
        "/users", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["message"] == "Bạn không có quyền thực hiện thao tác này"

    admin_token = create_access_token(
        {"sub": str(admin_id), "email": "admin@example.com", "role": "ADMIN"}
    )
    result = client.get(
        "/users?search=inactive&is_active=false",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert result.status_code == 200
    assert [user["email"] for user in result.json()["data"]] == ["inactive@example.com"]


def test_login_rate_limit_blocks_sixth_failed_attempt(auth_context) -> None:
    client, _ = auth_context
    register_user(client)

    for _ in range(5):
        response = login_user(client, "student@example.com", "WrongPassword")
        assert response.status_code == 401

    blocked = login_user(client, "student@example.com", "WrongPassword")
    assert blocked.status_code == 429
    assert blocked.json()["errors"]["code"] == "HTTP_429"
    assert int(blocked.headers["retry-after"]) >= 1
