# Dữ liệu test Tiết 3

Chạy dữ liệu mẫu:

```powershell
python -m scripts.seed
```

Tất cả tài khoản dùng mật khẩu `ChangeMe123!`.

| Email | Role hệ thống | Vai trò câu lạc bộ |
|---|---|---|
| admin@club.example.com | ADMIN | Owner Công nghệ, member Thể thao |
| member@club.example.com | USER | Member Công nghệ, owner Âm nhạc, member Tình nguyện |
| an@club.example.com | USER | Member Công nghệ, owner Thể thao |
| binh@club.example.com | USER | Member Âm nhạc, owner Tình nguyện |
| chi@club.example.com | USER | Member Âm nhạc và Tình nguyện |
| dung@club.example.com | USER | Member Thể thao, outsider các club còn lại |

ID có thể khác khi tạo database mới. Dùng `GET /users` bằng ADMIN để xem user ID và
`GET /clubs` bằng từng tài khoản để xem club ID.

## Kịch bản Task 1-7

### Task 1 - Tạo club

Login `dung@club.example.com`, gọi `POST /clubs`. Dũng trở thành OWNER của club mới.

### Task 2 - Danh sách/search

Login admin: thấy Công nghệ và Thể thao. Search `Công nghệ` chỉ còn một kết quả.

### Task 3 - Chi tiết

Với club Công nghệ: admin/member/An nhận `200`; Dũng nhận `403`.

### Task 4 - Cập nhật/xóa

Với club Công nghệ: admin sửa được; member nhận `403`. Nên tạo club mới ở Task 1
để thử DELETE, tránh làm mất club seed khỏi danh sách.

### Task 5 - Thêm member

Với club Công nghệ: admin thêm Dũng thành công; thêm Dũng lần hai nhận `400`;
member thử thêm nhận `403`.

### Task 6 - Xóa member

Admin xóa Dũng khỏi Công nghệ nhận `204`; xóa admin (OWNER) nhận `400`.

### Task 7 - Danh sách member

Admin/member/An xem member Công nghệ nhận `200`; Dũng sau khi bị xóa nhận `403`.

## Tài khoản ADMIN

ADMIN có thể gọi:

```text
GET /users?search=...
```

để lấy ID trước khi thêm member. Role hệ thống `ADMIN/USER` và role trong club
`OWNER/MEMBER` là hai loại quyền khác nhau.
