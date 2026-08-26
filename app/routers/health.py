from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.responses import success_response
from app.schemas.common import ApiResponse

router = APIRouter(tags=["System"])


@router.get("/health", response_model=ApiResponse[dict[str, str]], summary="Kiểm tra trạng thái API")
def health_check() -> dict:
    """Kiểm tra tiến trình API đang hoạt động."""
    return success_response({"status": "healthy"}, "API đang hoạt động")


@router.get(
    "/health/database",
    response_model=ApiResponse[dict[str, str]],
    summary="Kiểm tra kết nối cơ sở dữ liệu",
)
def database_health_check(db: Session = Depends(get_db)) -> dict:
    """Thực thi SELECT 1 để kiểm tra kết nối database."""
    db.execute(text("SELECT 1"))
    return success_response(
        {"status": "healthy", "database": "connected"},
        "Kết nối cơ sở dữ liệu thành công",
    )
