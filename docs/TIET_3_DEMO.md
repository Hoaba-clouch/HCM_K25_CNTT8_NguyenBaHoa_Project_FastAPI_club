# Kịch bản kiểm tra Tiết 3

## Chuẩn bị

```powershell
.\.venv\Scripts\Activate.ps1
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

Mở <http://127.0.0.1:8000/docs>, login bằng tài khoản seed và bấm **Authorize**.

```text
admin@club.example.com  / ChangeMe123!
member@club.example.com / ChangeMe123!
```

## 1. Tạo câu lạc bộ

`POST /clubs` với `name`, `description`. User hiện tại trở thành `owner_id` và một
dòng `club_members` role `OWNER` được tạo tự động.

## 2. Danh sách câu lạc bộ

`GET /clubs?search=...` chỉ trả club mà user có membership và chưa bị soft-delete.

## 3. Chi tiết câu lạc bộ

`GET /clubs/{club_id}` trả `200` cho member; user ngoài club nhận `403`; club không
tồn tại hoặc đã xóa nhận `404`.

## 4. Cập nhật và xóa

- `PATCH /clubs/{club_id}`: chỉ cập nhật trường được gửi.
- `PUT /clubs/{club_id}`: thay name và description.
- `DELETE /clubs/{club_id}`: soft delete.

Ba endpoint chỉ owner được gọi; member nhận `403`.

## 5. Thêm thành viên

`POST /clubs/{club_id}/members` với JSON `{"user_id": 2}`. Chỉ owner được thêm;
user không tồn tại nhận `404`, user đã là member nhận `400`.

## 6. Xóa thành viên

`DELETE /clubs/{club_id}/members/{user_id}`. Chỉ owner được gọi; không cho xóa
membership `OWNER`, nhờ đó không mất owner cuối cùng.

## 7. Danh sách thành viên

`GET /clubs/{club_id}/members` cho owner/member, trả `club_id`, `user_id`, `role`,
`joined_at`.

## 8. Validation

- Name trống hoặc chỉ có dấu cách: `422`.
- Name dài hơn 150 ký tự: `422`.
- Club/user/member không tồn tại: `404`.
- Không đúng quyền: `403`.
- Thêm member trùng hoặc xóa owner: `400`.

## 9. Activity log bonus

Bảng `activity_logs` ghi các action: `CLUB_CREATED`, `CLUB_UPDATED`, `CLUB_DELETED`,
`MEMBER_ADDED`, `MEMBER_REMOVED`. Không có API xem log vì task chỉ yêu cầu lưu.

## 10. Soft delete bonus

DELETE không xóa row `clubs`; nó đặt `is_deleted=true`, ghi `deleted_at`. Các API
list/detail coi club này như không tồn tại.

## Automated tests

```powershell
python -m pytest -v
```

Test Tiết 3 nằm tại `tests/test_clubs.py`.
