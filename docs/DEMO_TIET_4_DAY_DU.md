# DEMO ĐẦY ĐỦ TIẾT 4 - HOẠT ĐỘNG CÂU LẠC BỘ

Tài liệu này dùng để demo 10 task bắt buộc của Tiết 4 trên Swagger.
Comment và Attachment là task không bắt buộc nên chưa triển khai.

## 1. Chuẩn bị

### Chạy dự án

```powershell
.\.venv\Scripts\Activate.ps1
python -m scripts.seed
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Swagger:

```text
http://127.0.0.1:8001/docs
```

Mật khẩu chung: `ChangeMe123!`

| Tài khoản | Vai trò tại CLB Công nghệ |
|---|---|
| `admin@club.example.com` | OWNER |
| `member@club.example.com` | MEMBER, dùng làm assignee |
| `an@club.example.com` | MEMBER thường |
| `binh@club.example.com` | Người ngoài CLB Công nghệ |

CLB Công nghệ thường có `club_id=1`. Nếu ID trên máy khác, gọi
`GET /clubs` để lấy ID thực tế.

### Đăng nhập

1. Gọi `POST /auth/login`.
2. Nhập email vào `username`, mật khẩu vào `password`.
3. Lấy `data.access_token`.
4. Bấm **Authorize** và nhập `Bearer ACCESS_TOKEN`.
5. Muốn đổi tài khoản thì logout token cũ và Authorize bằng token mới.

### Thứ tự demo

```text
Task 1 → 2 → 3 → 4 → 6 → 7 → 8 → 9 → 10 → Task 5
```

Task 5 để cuối vì thao tác này xóa hoạt động.

---

## Task 1 - Tạo hoạt động

Đăng nhập bằng owner hoặc member của CLB.

```http
POST /clubs/1/activities
```

```json
{
  "title": "Demo workshop FastAPI",
  "description": "Chuẩn bị phòng và nội dung",
  "assignee_id": 2,
  "status": "TODO",
  "priority": "HIGH",
  "due_date": "2026-09-10T08:00:00"
}
```

Nếu user `2` không phải member trên máy hiện tại, dùng
`GET /users?search=member@club.example.com` bằng admin để lấy ID đúng.

Kết quả:

- HTTP `201 Created`.
- Response đủ 6 trường.
- Ghi lại `data.id` dưới tên `ACTIVITY_ID`.

Case lỗi:

- Người ngoài CLB tạo: `403`.
- Assignee ngoài CLB: `400`.
- Title trống hoặc enum sai: `422`.

Nói với thầy:

> Người tạo phải thuộc CLB. Nếu có assignee, hệ thống kiểm tra người đó cũng là
> thành viên đang hoạt động trong đúng CLB rồi mới lưu ClubActivity.

File: `app/routers/activities.py`, hàm `create_activity`.

---

## Task 2 - Danh sách hoạt động

```http
GET /clubs/1/activities
```

Giữ mặc định:

```text
limit=20
offset=0
sort_by=created_at
sort_order=desc
```

Kết quả:

- HTTP `200 OK`.
- `data` chứa hoạt động Task 1.
- Chỉ chứa hoạt động của CLB 1.

Case lỗi: đăng nhập người ngoài CLB rồi gọi API, kết quả `403`.

Nói với thầy:

> Query luôn có điều kiện ClubActivity.club_id bằng club.id nên không thể lộ
> hoạt động của CLB khác. Người gọi phải có membership trong CLB.

File: `app/routers/activities.py`, hàm `list_activities`.

---

## Task 3 - Chi tiết hoạt động

Thay `ACTIVITY_ID` bằng ID của Task 1:

```http
GET /activities/ACTIVITY_ID
```

Case đúng:

- Dùng owner hoặc member.
- Kết quả `200`.
- `data.id` đúng bằng `ACTIVITY_ID`.

Case không tồn tại:

```http
GET /activities/999999
```

Kết quả: `404`.

Case người ngoài:

- Đăng nhập `binh@club.example.com`.
- Gọi lại `GET /activities/ACTIVITY_ID`.
- Kết quả `403`.

Nói với thầy:

> Hệ thống tìm activity, lấy activity.club rồi kiểm tra current user có membership
> trong CLB đó. Biết ID nhưng không thuộc CLB vẫn không xem được.

File: hàm `get_activity` và service `get_activity_or_404`.

---

## Task 4 - Cập nhật hoạt động

Đăng nhập owner:

```http
PATCH /activities/ACTIVITY_ID
```

```json
{
  "title": "Demo workshop FastAPI nâng cao",
  "priority": "MEDIUM"
}
```

Kết quả:

- HTTP `200`.
- `title` và `priority` thay đổi.
- Các trường không gửi vẫn giữ nguyên.

Request rỗng:

```json
{}
```

Kết quả: `400`.

Nói với thầy:

> PATCH dùng model_dump(exclude_unset=True), nên chỉ cập nhật trường client gửi,
> không ghi đè những trường còn lại.

File: hàm `update_activity`, schema `ActivityUpdate`.

---

## Task 5 - Xóa hoạt động

Thực hiện task này cuối cùng. Tạo riêng một bản ghi để xóa:

```http
POST /clubs/1/activities
```

```json
{
  "title": "Hoạt động dùng để demo DELETE",
  "description": "Bản ghi sẽ bị xóa",
  "assignee_id": 2,
  "status": "TODO",
  "priority": "LOW"
}
```

Ghi `data.id` thành `DELETE_ACTIVITY_ID`.

Case member:

- Đăng nhập `member@club.example.com`.
- Gọi `DELETE /activities/DELETE_ACTIVITY_ID`.
- Kết quả `403`.

Case owner:

- Đăng nhập `admin@club.example.com`.
- Gọi lại DELETE.
- Kết quả `204 No Content`, body rỗng.

Gọi lại `GET /activities/DELETE_ACTIVITY_ID`, kết quả `404`.

Nói với thầy:

> Chỉ OWNER được xóa. Hoạt động được hard delete vì đề không yêu cầu soft delete
> cho activity. Thành công trả 204 và không có body.

File: hàm `delete_activity` và `require_activity_delete_permission`.

---

## Task 6 - Giao việc

Đăng nhập owner, gọi:

```http
PATCH /activities/ACTIVITY_ID
```

Gán member hợp lệ:

```json
{
  "assignee_id": 2
}
```

Kết quả: `200`.

Gán người ngoài CLB:

```json
{
  "assignee_id": 8
}
```

ID `8` chỉ là ví dụ. Dùng `GET /users?search=binh` để lấy ID thật.
Kết quả: `400`, thông báo người được giao phải là thành viên CLB.

Bỏ giao việc:

```json
{
  "assignee_id": null
}
```

Kết quả: `200`. Sau đó gán lại member để demo Task 7.

Nói với thầy:

> current_user là người gửi PATCH, assignee_id là người nhận việc. Owner được
> đổi assignee, nhưng người nhận phải có membership trong đúng CLB và tài khoản
> đang hoạt động.

File: `validate_assignee` trong `app/services/activities.py`.

---

## Task 7 - Workflow

Đảm bảo `member@club.example.com` đang là assignee, rồi đăng nhập tài khoản này.

Bắt đầu:

```json
{
  "status": "IN_PROGRESS"
}
```

Gửi tới `PATCH /activities/ACTIVITY_ID`, kết quả `200`.

Hoàn thành:

```json
{
  "status": "DONE"
}
```

Kết quả `200`.

Status sai:

```json
{
  "status": "STARTED"
}
```

Kết quả `422`.

Priority sai:

```json
{
  "priority": "URGENT"
}
```

Kết quả `422`.

Nói với thầy:

> Status dùng enum TODO, IN_PROGRESS, DONE; priority dùng LOW, MEDIUM, HIGH.
> Giá trị ngoài enum bị Pydantic trả 422. Assignee chỉ được cập nhật status.

File: `app/models/activity.py` và `app/schemas/activity.py`.

---

## Task 8 - Search và filter

Gọi `GET /clubs/1/activities` với:

```text
status=DONE
priority=MEDIUM
assignee_id=2
search=FastAPI
```

Kết quả chỉ chứa hoạt động đồng thời thỏa tất cả điều kiện.

Đổi thành:

```text
search=khong-ton-tai
```

Kết quả vẫn `200`, nhưng `data=[]`.

Thử `status=STARTED`, kết quả `422`.

Nói với thầy:

> status, priority, assignee_id và title được nối vào cùng một SQLAlchemy
> statement nên có thể kết hợp theo AND. Không có kết quả trả list rỗng, không
> phải 404.

File: hàm `list_activities`.

---

## Task 9 - Pagination và sort

Nên tạo thêm vài hoạt động có `due_date` khác nhau.

Trang đầu:

```text
GET /clubs/1/activities
limit=2
offset=0
sort_by=due_date
sort_order=asc
```

Kết quả: tối đa 2 hoạt động có hạn gần nhất.

Trang sau:

```text
limit=2
offset=2
sort_by=due_date
sort_order=asc
```

Kết quả: bỏ qua 2 hoạt động đầu và lấy tối đa 2 hoạt động tiếp.

Validation:

- `limit=0`: kết quả `422`.
- `limit=101`: kết quả `422`.
- `offset=-1`: kết quả `422`.
- `sort_by=title`: kết quả `422`.

Nói với thầy:

> Hệ thống filter trước, sắp xếp tiếp theo, sau đó mới offset và limit. Limit từ
> 1 đến 100, offset không âm, sort theo created_at hoặc due_date với asc/desc.

File: cuối hàm `list_activities`.

---

## Task 10 - Permission matrix

Dùng một `ACTIVITY_ID` và lần lượt đổi tài khoản:

| Người dùng | Thao tác | Body | Kết quả |
|---|---|---|---|
| OWNER | PATCH | `{"title":"Owner đổi tên"}` | `200` |
| ASSIGNEE | PATCH | `{"status":"DONE"}` | `200` |
| ASSIGNEE | PATCH | `{"title":"Tự đổi tên"}` | `403` |
| MEMBER thường | GET detail | Không có | `200` |
| MEMBER thường | PATCH | `{"status":"DONE"}` | `403` |
| OUTSIDER | GET detail | Không có | `403` |
| MEMBER/ASSIGNEE | DELETE | Không có | `403` |
| OWNER | DELETE | Không có | `204` |

Nói với thầy:

> Member được tạo và xem. Owner cập nhật mọi trường và xóa. Assignee được xác
> định qua activity.assignee_id và chỉ cập nhật status. Member thường không được
> sửa/xóa. Đã đăng nhập nhưng thiếu quyền là 403; token không hợp lệ mới là 401.

File: `require_activity_update_permission` và
`require_activity_delete_permission`.

---

## Ma trận quyền tổng kết

| Người dùng | Tạo | Danh sách | Chi tiết | PATCH | DELETE |
|---|---:|---:|---:|---:|---:|
| OWNER | `201` | `200` | `200` | Mọi trường: `200` | `204` |
| ASSIGNEE | `201` | `200` | `200` | Chỉ status: `200` | `403` |
| MEMBER | `201` | `200` | `200` | `403` | `403` |
| OUTSIDER | `403` | `403` | `403` | `403` | `403` |

## Vị trí code

| Phần | File |
|---|---|
| Model và enum | `app/models/activity.py` |
| Schema Create/Update/Response | `app/schemas/activity.py` |
| Năm API hoạt động | `app/routers/activities.py` |
| Assignee và permission | `app/services/activities.py` |
| Membership CLB | `app/services/clubs.py` |
| Đăng ký router | `app/main.py` |
| Test Tiết 4 | `tests/test_activities.py` |

## Checklist trước khi lên demo

- [ ] Chạy seed thành công.
- [ ] Swagger mở được trên cổng 8001.
- [ ] Đăng nhập được các tài khoản mẫu.
- [ ] Xác định đúng `club_id` và các user ID thực tế.
- [ ] Tạo hoạt động và ghi lại `ACTIVITY_ID`.
- [ ] Demo Task 5 DELETE sau cùng.
- [ ] Dùng access token, không dùng refresh token trong Authorize.
- [ ] Nhớ: `401` sai xác thực, `403` thiếu quyền, `404` không tồn tại,
      `422` sai schema hoặc enum.
