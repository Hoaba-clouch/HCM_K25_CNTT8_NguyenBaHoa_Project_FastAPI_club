# TIẾT 4 NÂNG CAO - COMMENT VÀ ATTACHMENT

## Phạm vi

Hai task bonus đã triển khai:

1. Comment cho hoạt động; chỉ member của CLB được tạo và xem.
2. Upload file đính kèm; chỉ member được upload/xem, có kiểm tra loại và dung lượng.

## Database

Migration: `alembic/versions/20260826_0003_activity_comments_attachments.py`.

### activity_comments

| Trường | Ý nghĩa |
|---|---|
| id | Khóa chính |
| activity_id | Hoạt động được bình luận |
| author_id | Người bình luận |
| content | Nội dung, tối đa 2000 ký tự |
| created_at | Thời gian tạo |

### activity_attachments

| Trường | Ý nghĩa |
|---|---|
| id | Khóa chính |
| activity_id | Hoạt động có file |
| uploaded_by_id | Người upload |
| original_filename | Tên file gốc đã loại bỏ đường dẫn |
| stored_filename | Tên UUID dùng để lưu, tránh trùng |
| file_path | Đường dẫn file |
| content_type | MIME type |
| size_bytes | Dung lượng |
| created_at | Thời gian upload |

## Quyền

| Người dùng | Tạo comment | Xem comment | Upload | Xem attachment |
|---|---:|---:|---:|---:|
| OWNER | Có | Có | Có | Có |
| MEMBER | Có | Có | Có | Có |
| ASSIGNEE | Có | Có | Có | Có |
| Người ngoài CLB | 403 | 403 | 403 | 403 |

OWNER cũng là member trong bảng `club_members`. Assignee được phép vì khi giao
việc đã bắt buộc người đó là member.

## API Comment

### Tạo comment

```http
POST /activities/{activity_id}/comments
```

```json
{
  "content": "Cần chuẩn bị máy chiếu cho workshop"
}
```

Kết quả: `201 Created`.

Case lỗi:

- Content chỉ có khoảng trắng: `422`.
- Content quá 2000 ký tự: `422`.
- Activity không tồn tại: `404`.
- Người ngoài CLB: `403`.
- Token sai hoặc thiếu: `401`.

### Danh sách comment

```http
GET /activities/{activity_id}/comments?offset=0&limit=50
```

Kết quả: `200 OK`. Danh sách sắp xếp từ comment cũ đến mới.

## API Attachment

### Upload

```http
POST /activities/{activity_id}/attachments
Content-Type: multipart/form-data
```

Trên Swagger bấm **Choose File** tại trường `file`.

Cho phép:

| Phần mở rộng | MIME type |
|---|---|
| .pdf | application/pdf |
| .jpg, .jpeg | image/jpeg |
| .png | image/png |

Dung lượng tối đa mặc định: 5 MB.

Kết quả hợp lệ: `201 Created`.

Case lỗi:

- Đuôi file khác PDF/JPG/JPEG/PNG: `400`.
- MIME type không khớp đuôi: `400`.
- File rỗng: `400`.
- File lớn hơn 5 MB: `413`.
- Người ngoài CLB: `403`.
- Activity không tồn tại: `404`.

File được lưu theo dạng:

```text
uploads/activities/{activity_id}/{uuid}.{extension}
```

Tên UUID tránh ghi đè file trùng tên. `Path(filename).name` loại bỏ thành phần
đường dẫn như `../../`, tránh path traversal. Thư mục `uploads/` đã được thêm
vào `.gitignore`.

### Danh sách attachment

```http
GET /activities/{activity_id}/attachments
```

Kết quả `200 OK`, trả metadata chứ không trả nội dung nhị phân của file.

## Cấu hình môi trường

```env
ATTACHMENT_UPLOAD_DIR=uploads
MAX_ATTACHMENT_SIZE_BYTES=5242880
```

## Luồng code

### Comment

```text
JWT → get activity → kiểm tra club member → validate content
→ tạo ActivityComment → commit → response 201
```

### Attachment

```text
JWT → get activity → kiểm tra club member
→ kiểm tra extension và MIME → đọc tối đa max_size + 1 byte
→ kiểm tra rỗng/dung lượng → tạo tên UUID → lưu file
→ lưu metadata database → response 201
```

Nếu lưu metadata database lỗi, file vừa lưu được xóa để không tạo file rác.
Khi OWNER xóa activity, các file vật lý của activity cũng được dọn sau commit.

## Vị trí code

| Nội dung | File |
|---|---|
| Model | `app/models/activity.py` |
| Schema | `app/schemas/activity_extra.py` |
| Router | `app/routers/activity_extras.py` |
| Xử lý file | `app/services/attachments.py` |
| Migration | `alembic/versions/20260826_0003_activity_comments_attachments.py` |
| Test | `tests/test_activities.py` |

## Cách báo cáo ngắn

> Comment và attachment đều gắn với activity. Em tìm activity trước, lấy CLB và
> kiểm tra current user có membership nên người ngoài nhận 403. Comment được
> validate nội dung. Attachment kiểm tra extension, MIME type và giới hạn 5 MB;
> tên lưu dùng UUID, tên gốc được làm sạch và metadata được lưu trong database.
