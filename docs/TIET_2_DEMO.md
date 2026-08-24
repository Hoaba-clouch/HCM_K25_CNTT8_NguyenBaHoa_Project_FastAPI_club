# Kịch bản kiểm tra Tiết 2

## Chuẩn bị

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

Mở Swagger tại <http://127.0.0.1:8000/docs>.

## 1. Register

Gọi `POST /auth/register` với JSON:

```json
{
  "email": "student@example.com",
  "full_name": "Nguyễn Văn A",
  "password": "Password123"
}
```

Kết quả đúng là `201`; response không có `password` hoặc `password_hash`. Gọi lại
cùng email (kể cả đổi chữ hoa/chữ thường) phải nhận `400`.

## 2. Password hashing

`app/core/security.py` dùng bcrypt để hash và verify. `app/services/auth.py` chỉ
ghi `password_hash` vào model; plain password không được lưu trong database.

## 3. Login

Gọi `POST /auth/login` dưới dạng form:

```text
username=student@example.com
password=Password123
```

Trường tên là `username` vì Swagger theo OAuth2, nhưng giá trị thực tế là email.
Response gồm `access_token`, `refresh_token`, `token_type` và `expires_in`. Access
payload có `sub`, `email`, `role`, `type`, `iat`, `exp`; refresh payload tối giản chỉ
có `sub`, `type`, `exp`. Hai loại token được ký bằng hai secret khác nhau.

## 4. Current user

Sao chép `access_token`, bấm **Authorize** trong Swagger và nhập token. Gọi
`GET /users/me` để nhận hồ sơ hiện tại mà không lộ `password_hash`.

Luồng xử lý: `OAuth2PasswordBearer -> decode access token -> đọc sub -> tìm User
trong DB -> kiểm tra is_active -> trả UserResponse`.

## 5. Role guard

Đăng nhập `member@club.example.com`, authorize rồi gọi `GET /users`: kết quả `403`.
Đăng nhập `admin@club.example.com`, gọi lại endpoint: kết quả `200`.

## 6. Danh sách/search user

Với token ADMIN, thử:

```text
GET /users?search=admin
GET /users?is_active=true
GET /users?search=club.example.com&is_active=true&offset=0&limit=20
```

Search áp dụng cho cả `full_name` và `email`; `is_active` lọc trạng thái.

## 7. Lỗi nghiệp vụ

- Sai email hoặc password: `401`.
- Access token sai hoặc dùng refresh token làm access token: `401`.
- Token hết hạn: `401` với message riêng.
- Tài khoản không active: `403`.
- USER gọi endpoint ADMIN: `403`.

## 8. Refresh token (bonus)

Gọi `POST /auth/refresh`:

```json
{
  "refresh_token": "<refresh_token từ login>"
}
```

Kết quả là cặp access/refresh token mới. Access token không thể dùng thay refresh
token vì JWT có claim `type`.

## 9. Rate limit (bonus)

Đăng nhập sai cùng email 5 lần trong 60 giây. Lần thứ 6 trả `429` và header
`Retry-After`. Đăng nhập đúng sẽ xóa số lần thất bại của khóa IP + email đó.

Rate limit hiện lưu trong memory, phù hợp mức demo một process. Khi triển khai nhiều
server cần chuyển bộ đếm sang Redis.

## 10. Automated tests

```powershell
python -m pytest -v
```

`tests/test_auth.py` kiểm tra register, bcrypt, duplicate email, login, access token,
refresh token, token hết hạn/sai loại, inactive user, role guard, search/filter và
rate limit.
