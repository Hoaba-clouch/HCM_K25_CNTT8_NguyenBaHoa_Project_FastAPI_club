from fastapi.testclient import TestClient

from app.main import app


HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
DOCUMENTED_ERROR_CODES = {"400", "401", "403", "404", "413", "422", "500"}


def test_every_public_operation_has_complete_swagger_metadata() -> None:
    document = app.openapi()
    operations = [
        operation
        for path_item in document["paths"].values()
        for method, operation in path_item.items()
        if method in HTTP_METHODS
    ]

    assert operations
    for operation in operations:
        assert operation.get("tags")
        assert operation.get("summary")
        assert operation.get("description")
        assert operation.get("responses")
        assert DOCUMENTED_ERROR_CODES.issubset(operation["responses"])


def test_swagger_documents_success_and_six_field_error_models() -> None:
    document = app.openapi()
    schemas = document["components"]["schemas"]

    assert "ErrorResponse" in schemas
    assert set(schemas["ErrorResponse"]["required"]) == {
        "success",
        "status_code",
        "message",
        "data",
        "errors",
        "timestamp",
    }

    create_activity = document["paths"]["/clubs/{club_id}/activities"]["post"]
    assert "201" in create_activity["responses"]
    assert "ApiResponse_ActivityResponse_" in str(create_activity["responses"]["201"])

    delete_activity = document["paths"]["/activities/{activity_id}"]["delete"]
    assert "204" in delete_activity["responses"]


def test_health_response_matches_six_field_standard() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert set(response.json()) == {
        "success",
        "status_code",
        "message",
        "data",
        "errors",
        "timestamp",
    }
