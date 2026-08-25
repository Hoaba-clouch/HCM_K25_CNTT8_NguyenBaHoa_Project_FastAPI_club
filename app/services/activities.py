from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.activity import ClubActivity
from app.models.club import Club, ClubMemberRole
from app.models.user import User
from app.services.clubs import get_membership


def get_activity_or_404(db: Session, activity_id: int) -> ClubActivity:
    activity = db.get(ClubActivity, activity_id)
    if activity is None or activity.club.is_deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy hoạt động")
    return activity


def validate_assignee(db: Session, club: Club, assignee_id: int | None) -> None:
    if assignee_id is None:
        return
    membership = get_membership(db, club.id, assignee_id)
    if membership is None:
        raise HTTPException(
            status_code=400,
            detail="Người được giao phải là thành viên câu lạc bộ",
        )
    if not membership.user.is_active:
        raise HTTPException(
            status_code=400,
            detail="Không thể giao việc cho tài khoản đã bị vô hiệu hóa",
        )


def require_activity_update_permission(
    db: Session,
    activity: ClubActivity,
    user: User,
    changed_fields: set[str],
) -> None:
    membership = get_membership(db, activity.club_id, user.id)
    is_owner = membership is not None and membership.role == ClubMemberRole.OWNER
    is_assignee = activity.assignee_id == user.id
    if not is_owner and not is_assignee:
        raise HTTPException(
            status_code=403,
            detail="Chỉ chủ câu lạc bộ hoặc người được giao mới được cập nhật hoạt động",
        )
    if not is_owner and changed_fields != {"status"}:
        raise HTTPException(
            status_code=403,
            detail="Người được giao chỉ được cập nhật trạng thái hoạt động",
        )


def require_activity_delete_permission(
    db: Session,
    activity: ClubActivity,
    user: User,
) -> None:
    membership = get_membership(db, activity.club_id, user.id)
    if membership is None or membership.role != ClubMemberRole.OWNER:
        raise HTTPException(
            status_code=403,
            detail="Chỉ chủ câu lạc bộ được xóa hoạt động",
        )
