from datetime import UTC, datetime
from typing import Any


def success_response(data: Any, message: str, status_code: int = 200) -> dict[str, Any]:
    return {
        "success": True,
        "status_code": status_code,
        "message": message,
        "data": data,
        "errors": None,
        "timestamp": datetime.now(UTC),
    }
