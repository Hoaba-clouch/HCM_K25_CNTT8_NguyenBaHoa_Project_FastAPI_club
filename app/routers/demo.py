from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from app.core.responses import success_response
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/demo", tags=["Demo errors"])


@router.get("/errors/{status_code}", summary="Tạo lỗi HTTP để kiểm tra format response")
def demo_http_error(status_code: Literal["400", "403", "404", "500"]) -> None:
    """Phát sinh lỗi chủ động để kiểm tra schema lỗi thống nhất khi phát triển."""
    numeric_status = int(status_code)
    if numeric_status == 500:
        raise RuntimeError("Lỗi hệ thống mô phỏng")
    raise HTTPException(status_code=numeric_status, detail="Lỗi mô phỏng phục vụ demo")


@router.get("/validation", response_model=ApiResponse[dict[str, int]], summary="Tạo lỗi validation 422")
def demo_validation(value: int = Query(gt=0, description="Nhập 0 để tạo lỗi 422")) -> dict:
    """Kiểm tra response thành công hoặc lỗi validation 422 theo giá trị query."""
    return success_response({"value": value}, "Dữ liệu hợp lệ")
