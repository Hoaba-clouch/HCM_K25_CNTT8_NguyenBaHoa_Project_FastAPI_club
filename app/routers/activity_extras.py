from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.responses import success_response
from app.db.database import get_db
from app.dependencies.auth import get_current_user
from app.models.activity import ActivityAttachment, ActivityComment
from app.models.user import User
from app.schemas.activity_extra import (
    AttachmentResponse,
    CommentCreate,
    CommentResponse,
)
from app.schemas.common import ApiResponse
from app.services.activities import get_activity_or_404
from app.services.attachments import remove_attachment_file, save_attachment_file
from app.services.clubs import require_club_member

router = APIRouter(tags=["Activity collaboration"])


@router.post(
    "/activities/{activity_id}/comments",
    response_model=ApiResponse[CommentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Thêm bình luận cho hoạt động",
)
def create_activity_comment(
    activity_id: int,
    data: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Chỉ member của câu lạc bộ chứa hoạt động được thêm bình luận."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)

    comment = ActivityComment(
        activity_id=activity.id,
        author_id=current_user.id,
        content=data.content,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return success_response(
        comment,
        "Thêm bình luận thành công",
        status.HTTP_201_CREATED,
    )


@router.get(
    "/activities/{activity_id}/comments",
    response_model=ApiResponse[list[CommentResponse]],
    summary="Danh sách bình luận của hoạt động",
)
def list_activity_comments(
    activity_id: int,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Chỉ member được xem, kết quả sắp xếp từ bình luận cũ đến mới."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)

    statement = (
        select(ActivityComment)
        .where(ActivityComment.activity_id == activity.id)
        .order_by(ActivityComment.created_at.asc(), ActivityComment.id.asc())
        .offset(offset)
        .limit(limit)
    )
    comments = list(db.scalars(statement).all())
    return success_response(comments, "Lấy danh sách bình luận thành công")


@router.post(
    "/activities/{activity_id}/attachments",
    response_model=ApiResponse[AttachmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Upload file đính kèm cho hoạt động",
)
async def upload_activity_attachment(
    activity_id: int,
    file: UploadFile = File(..., description="PDF, JPG, JPEG hoặc PNG; tối đa 5 MB"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Member upload minh chứng; hệ thống kiểm tra extension, MIME type và kích thước."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)
    original_name, stored_name, file_path, size_bytes = await save_attachment_file(
        file,
        activity.id,
    )

    attachment = ActivityAttachment(
        activity_id=activity.id,
        uploaded_by_id=current_user.id,
        original_filename=original_name,
        stored_filename=stored_name,
        file_path=file_path,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=size_bytes,
    )
    db.add(attachment)
    try:
        db.commit()
    except Exception:
        db.rollback()
        remove_attachment_file(file_path)
        raise
    db.refresh(attachment)
    return success_response(
        attachment,
        "Upload file đính kèm thành công",
        status.HTTP_201_CREATED,
    )


@router.get(
    "/activities/{activity_id}/attachments",
    response_model=ApiResponse[list[AttachmentResponse]],
    summary="Danh sách file đính kèm của hoạt động",
)
def list_activity_attachments(
    activity_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Chỉ member được xem metadata file đính kèm của hoạt động."""
    activity = get_activity_or_404(db, activity_id)
    require_club_member(db, activity.club, current_user)

    statement = (
        select(ActivityAttachment)
        .where(ActivityAttachment.activity_id == activity.id)
        .order_by(ActivityAttachment.created_at.asc(), ActivityAttachment.id.asc())
    )
    attachments = list(db.scalars(statement).all())
    return success_response(attachments, "Lấy danh sách file đính kèm thành công")
