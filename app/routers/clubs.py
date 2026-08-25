from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.responses import success_response
from app.dependencies.auth import get_current_user
from app.models.club import Club, ClubMember, ClubMemberRole
from app.models.user import User
from app.schemas.club import ClubCreate, ClubMemberCreate, ClubMemberResponse, ClubResponse, ClubUpdate
from app.schemas.common import ApiResponse
from app.services.clubs import (
    add_activity_log,
    get_active_club,
    get_membership,
    require_club_member,
    require_club_owner,
)

router = APIRouter(prefix="/clubs", tags=["Clubs"])


@router.post("", response_model=ApiResponse[ClubResponse], status_code=status.HTTP_201_CREATED)
def create_club(
    data: ClubCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = Club(name=data.name, description=data.description, owner_id=current_user.id)
    db.add(club)
    db.flush()
    db.add(
        ClubMember(
            club_id=club.id,
            user_id=current_user.id,
            role=ClubMemberRole.OWNER,
        )
    )
    add_activity_log(db, club.id, current_user.id, "CLUB_CREATED")
    db.commit()
    db.refresh(club)
    return success_response(club, "Tạo câu lạc bộ thành công", status.HTTP_201_CREATED)


@router.get("", response_model=ApiResponse[list[ClubResponse]])
def list_my_clubs(
    search: str | None = Query(default=None, max_length=150),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    statement = (
        select(Club)
        .join(ClubMember, ClubMember.club_id == Club.id)
        .where(ClubMember.user_id == current_user.id, Club.is_deleted.is_(False))
        .order_by(Club.created_at.desc(), Club.id.desc())
    )
    if search and (normalized_search := search.strip()):
        statement = statement.where(Club.name.ilike(f"%{normalized_search}%"))
    clubs = list(db.scalars(statement).all())
    return success_response(clubs, "Lấy danh sách câu lạc bộ thành công")


@router.get("/{club_id}", response_model=ApiResponse[ClubResponse])
def get_club(
    club_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = get_active_club(db, club_id)
    require_club_member(db, club, current_user)
    return success_response(club, "Lấy chi tiết câu lạc bộ thành công")


@router.patch("/{club_id}", response_model=ApiResponse[ClubResponse])
def update_club(
    club_id: int,
    data: ClubUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = get_active_club(db, club_id)
    require_club_owner(club, current_user)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(club, field, value)
    add_activity_log(db, club.id, current_user.id, "CLUB_UPDATED")
    db.commit()
    db.refresh(club)
    return success_response(club, "Cập nhật câu lạc bộ thành công")


@router.put("/{club_id}", response_model=ApiResponse[ClubResponse])
def replace_club(
    club_id: int,
    data: ClubCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = get_active_club(db, club_id)
    require_club_owner(club, current_user)
    club.name = data.name
    club.description = data.description
    add_activity_log(db, club.id, current_user.id, "CLUB_UPDATED")
    db.commit()
    db.refresh(club)
    return success_response(club, "Thay thế thông tin câu lạc bộ thành công")


@router.delete("/{club_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_club(
    club_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    club = get_active_club(db, club_id)
    require_club_owner(club, current_user)
    club.is_deleted = True
    club.deleted_at = datetime.now(UTC).replace(tzinfo=None)
    add_activity_log(db, club.id, current_user.id, "CLUB_DELETED")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{club_id}/members",
    response_model=ApiResponse[ClubMemberResponse],
    status_code=status.HTTP_201_CREATED,
)
def add_club_member(
    club_id: int,
    data: ClubMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = get_active_club(db, club_id)
    require_club_owner(club, current_user)
    target_user = db.get(User, data.user_id)
    if target_user is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    if not target_user.is_active:
        raise HTTPException(status_code=400, detail="Không thể thêm tài khoản đã bị vô hiệu hóa")
    if get_membership(db, club.id, target_user.id) is not None:
        raise HTTPException(status_code=400, detail="Người dùng đã là thành viên câu lạc bộ")

    membership = ClubMember(
        club_id=club.id,
        user_id=target_user.id,
        role=ClubMemberRole.MEMBER,
    )
    db.add(membership)
    add_activity_log(
        db,
        club.id,
        current_user.id,
        "MEMBER_ADDED",
        details=f"user_id={target_user.id}",
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Người dùng đã là thành viên câu lạc bộ") from exc
    db.refresh(membership)
    return success_response(
        membership,
        "Thêm thành viên thành công",
        status.HTTP_201_CREATED,
    )


@router.get("/{club_id}/members", response_model=ApiResponse[list[ClubMemberResponse]])
def list_club_members(
    club_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    club = get_active_club(db, club_id)
    require_club_member(db, club, current_user)
    statement = select(ClubMember).where(ClubMember.club_id == club.id).order_by(ClubMember.joined_at)
    members = list(db.scalars(statement).all())
    return success_response(members, "Lấy danh sách thành viên thành công")


@router.delete("/{club_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_club_member(
    club_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    club = get_active_club(db, club_id)
    require_club_owner(club, current_user)
    membership = get_membership(db, club.id, user_id)
    if membership is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy thành viên")
    if membership.role == ClubMemberRole.OWNER:
        raise HTTPException(status_code=400, detail="Không thể xóa chủ sở hữu cuối cùng")

    db.delete(membership)
    add_activity_log(
        db,
        club.id,
        current_user.id,
        "MEMBER_REMOVED",
        details=f"user_id={user_id}",
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
