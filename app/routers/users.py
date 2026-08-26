from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.responses import success_response
from app.dependencies.auth import get_current_admin, get_current_user
from app.models.user import User
from app.schemas.user import UserResponse
from app.schemas.common import ApiResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=ApiResponse[UserResponse], summary="Xem hồ sơ cá nhân")
def read_current_user(current_user: User = Depends(get_current_user)) -> dict:
    """Trả hồ sơ của người dùng được xác định từ access token."""
    return success_response(current_user, "Lấy hồ sơ cá nhân thành công")


@router.get("", response_model=ApiResponse[list[UserResponse]], summary="Danh sách và tìm kiếm người dùng")
def list_users(
    search: str | None = Query(default=None, max_length=120),
    is_active: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_admin),
) -> dict:
    """Chỉ admin được xem, tìm theo tên hoặc email và lọc theo trạng thái."""
    statement = select(User).order_by(User.created_at.desc(), User.id.desc())
    if search and (normalized_search := search.strip()):
        pattern = f"%{normalized_search}%"
        statement = statement.where(
            or_(User.full_name.ilike(pattern), User.email.ilike(pattern))
        )
    if is_active is not None:
        statement = statement.where(User.is_active == is_active)
    users = list(db.scalars(statement.offset(offset).limit(limit)).all())
    return success_response(users, "Lấy danh sách người dùng thành công")
