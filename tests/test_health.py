import pytest
from fastapi import FastAPI, HTTPException, Query
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
RESPONSE_KEYS = {"success", "status_code", "message", "data", "errors", "timestamp"}


def assert_standard_response(body: dict, status_code: int, success: bool) -> None:
    assert set(body) == RESPONSE_KEYS
    assert body["status_code"] == status_code
    assert body["success"] is success


def test_health_check() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert_standard_response(body, 200, True)
    assert body["data"] == {"status": "healthy"}


def test_not_found_uses_standard_error_format() -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    body = response.json()
    assert_standard_response(body, 404, False)
    assert body["message"] == "Not Found"
    assert body["errors"] == {"code": "HTTP_404"}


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
    assert_standard_response(body, 422, False)
    assert body["errors"]["code"] == "VALIDATION_ERROR"
    assert body["errors"]["details"]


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
    body = response.json()
    assert_standard_response(body, status_code, False)
    assert body["message"] == "Lỗi nghiệp vụ"
    assert body["errors"] == {"code": f"HTTP_{status_code}"}


def test_openapi_contains_health_endpoints() -> None:
    document = client.get("/openapi.json").json()
    assert "/health" in document["paths"]
    assert "/health/database" in document["paths"]


@pytest.mark.parametrize("status_code", [400, 403, 404])
def test_demo_http_error_endpoints(status_code: int) -> None:
    response = client.get(f"/demo/errors/{status_code}")
    assert response.status_code == status_code
    assert response.json()["errors"]["code"] == f"HTTP_{status_code}"


def test_demo_validation_endpoint_returns_422() -> None:
    response = client.get("/demo/validation?value=0")
    assert response.status_code == 422
    assert response.json()["errors"]["code"] == "VALIDATION_ERROR"


def test_demo_internal_error_uses_safe_format() -> None:
    safe_client = TestClient(app, raise_server_exceptions=False)
    response = safe_client.get("/demo/errors/500")
    assert response.status_code == 500
    body = response.json()
    assert_standard_response(body, 500, False)
    assert body["message"] == "Đã xảy ra lỗi hệ thống"
    assert body["errors"] == {"code": "INTERNAL_SERVER_ERROR"}
