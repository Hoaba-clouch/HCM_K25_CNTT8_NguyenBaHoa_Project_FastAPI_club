from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings


ALLOWED_ATTACHMENT_TYPES = {
    ".pdf": {"application/pdf"},
    ".jpg": {"image/jpeg"},
    ".jpeg": {"image/jpeg"},
    ".png": {"image/png"},
}


async def save_attachment_file(
    file: UploadFile,
    activity_id: int,
) -> tuple[str, str, str, int]:
    original_filename = Path(file.filename or "").name
    suffix = Path(original_filename).suffix.lower()
    allowed_content_types = ALLOWED_ATTACHMENT_TYPES.get(suffix)
    if not original_filename or len(original_filename) > 255 or allowed_content_types is None:
        raise HTTPException(
            status_code=400,
            detail="Chỉ chấp nhận file PDF, JPG, JPEG hoặc PNG",
        )
    if file.content_type not in allowed_content_types:
        raise HTTPException(
            status_code=400,
            detail="Loại nội dung file không khớp với phần mở rộng",
        )

    content = await file.read(settings.max_attachment_size_bytes + 1)
    await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="File đính kèm không được rỗng")
    if len(content) > settings.max_attachment_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File đính kèm vượt quá dung lượng cho phép",
        )

    stored_filename = f"{uuid4().hex}{suffix}"
    directory = Path(settings.attachment_upload_dir) / "activities" / str(activity_id)
    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / stored_filename
    file_path.write_bytes(content)
    return original_filename, stored_filename, file_path.as_posix(), len(content)


def remove_attachment_file(file_path: str) -> None:
    path = Path(file_path)
    if path.is_file():
        path.unlink()
