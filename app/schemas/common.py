from datetime import datetime
from typing import Any, Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    success: Literal[True]
    status_code: int
    message: str
    data: T
    errors: None
    timestamp: datetime


class ErrorDetails(BaseModel):
    code: str
    details: Any = None


class ErrorResponse(BaseModel):
    success: Literal[False]
    status_code: int
    message: str
    data: None
    errors: ErrorDetails
    timestamp: datetime
