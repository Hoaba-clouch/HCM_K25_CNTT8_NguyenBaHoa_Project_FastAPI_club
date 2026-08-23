import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    content: dict[str, Any] = {
        "success": False,
        "error": {"code": code, "message": message},
    }
    if details is not None:
        content["error"]["details"] = details
    return JSONResponse(status_code=status_code, content=content, headers=headers)


def extract_http_error(exc: HTTPException, default_message: str) -> tuple[str, Any]:
    if isinstance(exc.detail, str):
        return exc.detail, None
    return default_message, exc.detail


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(400)
    async def bad_request_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message, details = extract_http_error(exc, "Yêu cầu không hợp lệ")
        return error_response(400, "HTTP_400", message, details)

    @app.exception_handler(403)
    async def forbidden_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message, details = extract_http_error(exc, "Bạn không có quyền truy cập")
        return error_response(403, "HTTP_403", message, details)

    @app.exception_handler(404)
    async def not_found_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message, details = extract_http_error(exc, "Không tìm thấy tài nguyên")
        return error_response(404, "HTTP_404", message, details)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message, details = extract_http_error(exc, "Yêu cầu không thể xử lý")
        return error_response(
            exc.status_code,
            f"HTTP_{exc.status_code}",
            message,
            details,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return error_response(
            422,
            "VALIDATION_ERROR",
            "Dữ liệu đầu vào không hợp lệ",
            jsonable_encoder(exc.errors()),
        )

    @app.exception_handler(Exception)
    async def unexpected_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled application error", exc_info=exc)
        return error_response(500, "INTERNAL_SERVER_ERROR", "Đã xảy ra lỗi hệ thống")
