from app.core.config import Settings


def test_settings_are_loaded_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test Club API")
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("APP_DEBUG", "false")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./test.db")
    monkeypatch.setenv("ACCESS_TOKEN_SECRET_KEY", "a-test-access-secret-key-with-safe-length")
    monkeypatch.setenv("REFRESH_TOKEN_SECRET_KEY", "a-different-refresh-secret-key-safe-length")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "45")
    monkeypatch.setenv("REFRESH_TOKEN_EXPIRE_DAYS", "10")

    config = Settings(_env_file=None)  # type: ignore[call-arg]

    assert config.app_name == "Test Club API"
    assert config.app_env == "testing"
    assert config.debug is False
    assert config.database_url == "sqlite:///./test.db"
    assert config.access_token_secret_key == "a-test-access-secret-key-with-safe-length"
    assert config.refresh_token_secret_key == "a-different-refresh-secret-key-safe-length"
    assert config.jwt_algorithm == "HS256"
    assert config.access_token_expire_minutes == 45
    assert config.refresh_token_expire_days == 10
