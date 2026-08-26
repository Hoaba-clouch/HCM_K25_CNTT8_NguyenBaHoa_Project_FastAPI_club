from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.models.activity import ActivityPriority, ActivityStatus, ClubActivity
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityResponse, ActivityUpdate
from app.schemas.common import ApiResponse
from app.services.attachments import remove_attachment_file
from app.services.activities import (
    get_activity_or_404,
    require_activity_delete_permission,
    require_activity_update_permission,
    validate_assignee,
)
from app.services.clubs import get_active_club, require_club_member

router = APIRouter(tags=["Club activities"])


@router.post(
    "/clubs/{club_id}/activities",
    response_model=ApiResponse[ActivityResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Tạo hoạt động câu lạc bộ",
)
def create_activity(
    club_id: int,
    data: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Member tạo hoạt động; assignee phải là thành viên đang hoạt động trong câu lạc bộ."""
    club = get_active_club(db, club_id)
    require_club_member(db, club, current_user)
    validate_assignee(db, club, data.assignee_id)

    activity = ClubActivity(club_id=club.id, **data.model_dump())
    db.add(activity)
    db.commit()
    db.refresh(activity)
    return success_response(
        activity,
        "Tạo hoạt động thành công",
        status.HTTP_201_CREATED,
    )


@router.get(
    "/clubs/{club_id}/activities",
    response_model=ApiResponse[list[ActivityResponse]],
    summary="Danh sách, tìm kiếm và lọc hoạt động",
)
def list_activities(
    club_id: int,
    activity_status: ActivityStatus | None = Query(default=None, alias="status"),
    priority: ActivityPriority | None = None,
    assignee_id: int | None = Query(default=None, gt=0),
    search: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    sort_by: Literal["created_at", "due_date"] = "created_at",
    sort_order: Literal["asc", "desc"] = "desc",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Member xem, tìm kiếm, lọc, phân trang và sắp xếp hoạt động trong đúng câu lạc bộ."""
    club = get_active_club(db, club_id)
    require_club_member(db, club, current_user)

    statement = select(ClubActivity).where(ClubActivity.club_id == club.id)
    if activity_status is not None:
        statement = statement.where(ClubActivity.status == activity_status)
    if priority is not None:
        statement = statement.where(ClubActivity.priority == priority)
    if assignee_id is not None:
        statement = statement.where(ClubActivity.assignee_id == assignee_id)
    if search and (normalized_search := search.strip()):
        statement = statement.where(ClubActivity.title.ilike(f"%{normalized_search}%"))

    sort_column = (
        ClubActivity.created_at if sort_by == "created_at" else ClubActivity.due_date
    )
    order = sort_column.asc() if sort_order == "asc" else sort_column.desc()
    statement = statement.order_by(order, ClubActivity.id.desc()).offset(offset).limit(limit)
    activities = list(db.scalars(statement).all())
    return success_response(activities, "Lấy danh sách hoạt động thành công")


@router.get(
    "/activities/{activity_id}",
    response_model=ApiResponse[ActivityResponse],
    summary="Chi tiết hoạt động câu lạc bộ",
)
def get_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Chỉ member của câu lạc bộ chứa hoạt động được xem chi tiết."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)
    return success_response(activity, "Lấy chi tiết hoạt động thành công")


@router.patch(
    "/activities/{activity_id}",
    response_model=ApiResponse[ActivityResponse],
    summary="Cập nhật hoạt động câu lạc bộ",
)
def update_activity(
    activity_id: int,
    data: ActivityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """OWNER sửa mọi trường; assignee chỉ được sửa status; PATCH không ghi đè trường không gửi."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)
    changes = data.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="Không có dữ liệu cần cập nhật")
    require_activity_update_permission(db, activity, current_user, set(changes))
    if "assignee_id" in changes:
        validate_assignee(db, activity.club, changes["assignee_id"])

    for field, value in changes.items():
        setattr(activity, field, value)
    db.commit()
    db.refresh(activity)
    return success_response(activity, "Cập nhật hoạt động thành công")


@router.delete(
    "/activities/{activity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Xóa hoạt động câu lạc bộ",
)
def delete_activity(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Chỉ OWNER được xóa hoạt động; thành công trả 204."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)
    require_activity_delete_permission(db, activity, current_user)
    attachment_paths = [item.file_path for item in activity.attachments]
    db.delete(activity)
    db.commit()
    for file_path in attachment_paths:
        remove_attachment_file(file_path)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
