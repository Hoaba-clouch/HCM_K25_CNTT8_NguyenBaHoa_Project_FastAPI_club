from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.club import ActivityLog, Club, ClubMember
from app.models.user import User


def get_active_club(db: Session, club_id: int) -> Club:
    club = db.get(Club, club_id)
    if club is None or club.is_deleted:
        raise HTTPException(status_code=404, detail="Không tìm thấy câu lạc bộ")
    return club


def get_membership(db: Session, club_id: int, user_id: int) -> ClubMember | None:
    return db.get(ClubMember, (club_id, user_id))


def require_club_member(db: Session, club: Club, user: User) -> ClubMember:
    membership = get_membership(db, club.id, user.id)
    if membership is None:
        raise HTTPException(status_code=403, detail="Bạn không phải thành viên câu lạc bộ")
    return membership


def require_club_owner(club: Club, user: User) -> None:
    if club.owner_id != user.id:
        raise HTTPException(status_code=403, detail="Chỉ chủ câu lạc bộ được thực hiện thao tác này")


def add_activity_log(
    db: Session,
    club_id: int,
    actor_id: int,
    action: str,
    details: str | None = None,
) -> None:
    db.add(
        ActivityLog(
            club_id=club_id,
            actor_id=actor_id,
            action=action,
            details=details,
        )
    )
