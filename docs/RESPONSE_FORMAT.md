# Chuẩn response API

Mọi response có body dùng đúng sáu trường top-level:

```json
{
  "success": true,
  "status_code": 200,
  "message": "Thao tác thành công",
  "data": {},
  "errors": null,
  "timestamp": "2026-08-25T10:00:00Z"
}
```

- `success`: thao tác thành công hay thất bại.
- `status_code`: HTTP status tương ứng.
- `message`: thông báo dễ đọc.
- `data`: dữ liệu nghiệp vụ; có thể là object, list hoặc null.
- `errors`: mã/chi tiết lỗi; thành công thì null.
- `timestamp`: thời điểm server tạo response theo UTC.

Response lỗi giữ cùng sáu trường:

```json
{
  "success": false,
  "status_code": 404,
  "message": "Không tìm thấy câu lạc bộ",
  "data": null,
  "errors": {"code": "HTTP_404"},
  "timestamp": "2026-08-25T10:00:00Z"
}
```

Hai endpoint DELETE của Tiết 3 vẫn trả `204 No Content` theo yêu cầu riêng, nên không
có body sáu trường.

`POST /auth/token` là endpoint kỹ thuật ẩn để Swagger OAuth2 đọc token theo chuẩn.
Endpoint công khai `POST /auth/login` vẫn trả response sáu trường.
