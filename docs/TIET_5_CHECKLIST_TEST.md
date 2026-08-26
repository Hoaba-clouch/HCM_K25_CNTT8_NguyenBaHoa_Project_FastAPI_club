# TIẾT 5 - CHECKLIST TEST API VÀ SWAGGER

## 1. Yêu cầu đã hoàn thành

Tiết 5 có ba task bắt buộc:

1. Lập checklist test luồng chính trên Swagger/Postman, gồm case đúng và case lỗi.
2. Sửa lỗi phát hiện khi integration test, không để lỗi nghiệp vụ thông thường trả 500.
3. Hoàn thiện Swagger: tag, summary, description, response model và status code.

## 2. Chuẩn bị

```powershell
.\.venv\Scripts\Activate.ps1
python -m scripts.seed
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

- Swagger: http://127.0.0.1:8001/docs
- Mật khẩu seed: `ChangeMe123!`
- Chạy tự động: `python -m pytest -q`

Mỗi response có body phải đủ sáu trường:

```text
success, status_code, message, data, errors, timestamp
```

DELETE thành công trả `204 No Content` và không có body.

## 3. Checklist Authentication và User

| STT | API | Case | Dữ liệu chính | Mong đợi |
|---:|---|---|---|---:|
| 1 | POST /auth/register | Đúng | Email mới, password hợp lệ | 201 |
| 2 | POST /auth/register | Email trùng | Email đã đăng ký | 400 |
| 3 | POST /auth/register | Sai schema | Email sai/password ngắn | 422 |
| 4 | POST /auth/login | Đúng | Email và mật khẩu đúng | 200 |
| 5 | POST /auth/login | Sai mật khẩu | Password sai | 401 |
| 6 | POST /auth/refresh | Đúng | Refresh token hợp lệ | 200 |
| 7 | POST /auth/refresh | Sai loại token | Truyền access token | 401 |
| 8 | GET /users/me | Đúng | Access token hợp lệ | 200 |
| 9 | GET /users/me | Thiếu token | Không Authorize | 401 |
| 10 | GET /users | Admin | Token admin | 200 |
| 11 | GET /users | User thường | Token user | 403 |
| 12 | GET /users | Search/filter | search và is_active | 200 |

Kiểm tra thêm:

- Access payload có `sub,email,role,type,iat,exp`.
- Refresh payload chỉ có `sub,type,exp`.
- Hai token dùng hai signing key khác nhau.
- Response user không có `password_hash`.

## 4. Checklist Club và Member

| STT | API | Case | Mong đợi |
|---:|---|---|---:|
| 1 | POST /clubs | User đăng nhập tạo CLB | 201 |
| 2 | POST /clubs | Name trống | 422 |
| 3 | GET /clubs | Chỉ danh sách CLB của tôi | 200 |
| 4 | GET /clubs/{id} | Member xem | 200 |
| 5 | GET /clubs/{id} | Người ngoài xem | 403 |
| 6 | GET /clubs/999999 | Không tồn tại | 404 |
| 7 | PATCH /clubs/{id} | Owner sửa | 200 |
| 8 | PATCH /clubs/{id} | Member sửa | 403 |
| 9 | PATCH /clubs/{id} | name=null | 422, không được 500 |
| 10 | POST /clubs/{id}/members | Owner thêm member | 201 |
| 11 | POST /clubs/{id}/members | Thêm trùng | 400 |
| 12 | POST /clubs/{id}/members | User không tồn tại | 404 |
| 13 | GET /clubs/{id}/members | Member xem | 200 |
| 14 | DELETE member | Owner xóa member | 204 |
| 15 | DELETE owner | Không cho xóa owner | 400 |
| 16 | DELETE club | Owner xóa mềm | 204 |

## 5. Checklist Activity

| STT | API | Case | Mong đợi |
|---:|---|---|---:|
| 1 | POST /clubs/{id}/activities | Member tạo hợp lệ | 201 |
| 2 | POST activity | Người tạo ngoài CLB | 403 |
| 3 | POST activity | Assignee ngoài CLB | 400 |
| 4 | POST activity | Title trống/enum sai | 422 |
| 5 | GET activities | Member xem đúng CLB | 200 |
| 6 | GET activities | Người ngoài CLB | 403 |
| 7 | GET activities | Filter kết hợp | 200 |
| 8 | GET activities | Không có kết quả | 200 và data=[] |
| 9 | GET activity detail | Member xem | 200 |
| 10 | GET activity detail | Người ngoài | 403 |
| 11 | GET activity detail | ID không tồn tại | 404 |
| 12 | PATCH activity | Owner sửa mọi trường | 200 |
| 13 | PATCH activity | Assignee chỉ sửa status | 200 |
| 14 | PATCH activity | Assignee sửa title | 403 |
| 15 | PATCH activity | Member thường sửa | 403 |
| 16 | PATCH activity | Body rỗng | 400 |
| 17 | PATCH activity | title/status/priority=null | 422, không được 500 |
| 18 | PATCH activity | Status/priority sai enum | 422 |
| 19 | DELETE activity | Member/assignee | 403 |
| 20 | DELETE activity | Owner | 204 |

## 6. Checklist search, filter, pagination và sort

Gọi `GET /clubs/{club_id}/activities`.

| Query | Ý nghĩa | Mong đợi |
|---|---|---|
| `status=TODO` | Lọc trạng thái | Chỉ TODO |
| `priority=HIGH` | Lọc ưu tiên | Chỉ HIGH |
| `assignee_id=2` | Lọc người nhận | Đúng user 2 |
| `search=FastAPI` | Tìm title | Title chứa FastAPI |
| Kết hợp bốn query | AND các điều kiện | Thỏa tất cả |
| `limit=2&offset=0` | Trang đầu | Tối đa 2 bản ghi |
| `limit=2&offset=2` | Trang sau | Bỏ qua 2 bản ghi |
| `sort_by=due_date&sort_order=asc` | Hạn gần trước | Thứ tự tăng |
| `limit=0` | Sai validation | 422 |
| `offset=-1` | Sai validation | 422 |
| `sort_by=title` | Cột không cho phép | 422 |

## 7. Checklist Swagger

Mở từng nhóm trên `/docs` và kiểm tra:

- [ ] Có tag và mô tả tag.
- [ ] Mỗi endpoint có summary.
- [ ] Mỗi endpoint có description.
- [ ] Success có response model cụ thể.
- [ ] POST tạo mới mô tả status 201.
- [ ] DELETE mô tả status 204.
- [ ] Có tài liệu lỗi 400, 401, 403, 404, 422 và 500.
- [ ] ErrorResponse hiển thị đủ sáu trường bắt buộc.
- [ ] Nút Authorize dùng được với OAuth2.
- [ ] Schema enum hiển thị danh sách giá trị hợp lệ.

Các tag:

- System
- Authentication
- Users
- Clubs
- Club activities
- Demo errors

## 8. Những bug đã sửa ở Tiết 5

### PATCH activity gửi null

Trước khi sửa, các request sau có thể đi tới cột NOT NULL và gây 500:

```json
{"title": null}
```

```json
{"status": null}
```

```json
{"priority": null}
```

Sau khi sửa, Pydantic trả `422`.

### PATCH club gửi name null

```json
{"name": null}
```

Sau khi sửa trả `422`, không chạm database và không gây 500.

### Swagger chưa đánh dấu đủ sáu trường

Đã tách `ApiResponse` và `ErrorResponse`; cả hai schema đều bắt buộc:

```text
success, status_code, message, data, errors, timestamp
```

## 9. Vị trí code Tiết 5

| Nội dung | File |
|---|---|
| Success/Error schema | `app/schemas/common.py` |
| Error handlers | `app/core/exceptions.py` |
| OpenAPI responses và tags | `app/core/openapi.py` |
| Metadata FastAPI | `app/main.py` |
| Validation activity | `app/schemas/activity.py` |
| Validation club | `app/schemas/club.py` |
| Test Swagger/quality | `tests/test_quality.py` |
| Test auth | `tests/test_auth.py` |
| Test club | `tests/test_clubs.py` |
| Test activity | `tests/test_activities.py` |

## 10. Cách báo cáo ngắn

> Tiết 5 em lập checklist test toàn bộ luồng đúng và lỗi trên Swagger/Postman,
> đồng thời duy trì pytest integration test. Trong quá trình test em phát hiện
> PATCH gửi null cho các cột bắt buộc có thể gây lỗi database, nên em chặn bằng
> Pydantic để trả 422 thay vì 500. Swagger đã có tag, summary, description,
> response model, status code và schema lỗi sáu trường thống nhất.
