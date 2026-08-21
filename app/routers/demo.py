from typing import Literal

from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/demo", tags=["Demo errors"])


@router.get("/errors/{status_code}", summary="Tạo lỗi HTTP để kiểm tra format response")
def demo_http_error(status_code: Literal["400", "403", "404", "500"]) -> None:
    numeric_status = int(status_code)
    if numeric_status == 500:
        raise RuntimeError("Lỗi hệ thống mô phỏng")
    raise HTTPException(status_code=numeric_status, detail="Lỗi mô phỏng phục vụ demo")


@router.get("/validation", summary="Tạo lỗi validation 422")
def demo_validation(value: int = Query(gt=0, description="Nhập 0 để tạo lỗi 422")) -> dict[str, int]:
    return {"value": value}
