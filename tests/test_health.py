import pytest
from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_not_found_uses_standard_error_format() -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json() == {
        "success": False,
        "error": {"code": "HTTP_404", "message": "Not Found"},
    }


def test_validation_error_uses_standard_error_format() -> None:
    from app.core.exceptions import register_exception_handlers

    validation_app = FastAPI()
    register_exception_handlers(validation_app)

    @validation_app.get("/validate")
    def validate(value: int = Query(gt=0)) -> dict[str, int]:
        return {"value": value}

    response = TestClient(validation_app).get("/validate?value=0")
    assert response.status_code == 422
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]


@pytest.mark.parametrize("status_code", [400, 403, 404])
def test_business_http_errors_use_standard_format(status_code: int) -> None:
    from app.core.exceptions import register_exception_handlers

    error_app = FastAPI()
    register_exception_handlers(error_app)

    @error_app.get("/error")
    def raise_error() -> None:
        raise HTTPException(status_code=status_code, detail="Lỗi nghiệp vụ")

    response = TestClient(error_app).get("/error")
    assert response.status_code == status_code
    assert response.json() == {
        "success": False,
        "error": {"code": f"HTTP_{status_code}", "message": "Lỗi nghiệp vụ"},
    }


def test_openapi_contains_health_endpoints() -> None:
    document = client.get("/openapi.json").json()
    assert "/health" in document["paths"]
    assert "/health/database" in document["paths"]


@pytest.mark.parametrize("status_code", [400, 403, 404])
def test_demo_http_error_endpoints(status_code: int) -> None:
    response = client.get(f"/demo/errors/{status_code}")
    assert response.status_code == status_code
    assert response.json()["error"]["code"] == f"HTTP_{status_code}"


def test_demo_validation_endpoint_returns_422() -> None:
    response = client.get("/demo/validation?value=0")
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_demo_internal_error_uses_safe_format() -> None:
    safe_client = TestClient(app, raise_server_exceptions=False)
    response = safe_client.get("/demo/errors/500")
    assert response.status_code == 500
    assert response.json() == {
        "success": False,
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Đã xảy ra lỗi hệ thống",
        },
    }
