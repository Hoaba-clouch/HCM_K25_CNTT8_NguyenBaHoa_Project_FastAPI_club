from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: bool
    status_code: int
    message: str
    data: T | None = None
    errors: Any = None
    timestamp: datetime
