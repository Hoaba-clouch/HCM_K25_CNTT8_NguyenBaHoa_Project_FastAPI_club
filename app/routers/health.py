from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.database import get_db

router = APIRouter(tags=["System"])


@router.get("/health", summary="Kiểm tra trạng thái API")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}


@router.get("/health/database", summary="Kiểm tra kết nối cơ sở dữ liệu")
def database_health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "healthy", "database": "connected"}

