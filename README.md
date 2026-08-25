# Student Club Management API

FastAPI backend quản lý người dùng, câu lạc bộ, thành viên và hoạt động câu lạc bộ.

## Yêu cầu

- Python 3.11+
- MySQL 8+

## Cài đặt

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Tạo database và tài khoản MySQL mẫu bằng tài khoản quản trị:

```powershell
mysql -u root -p < scripts/setup_mysql.sql
```

Hoặc sửa `DATABASE_URL` trong `.env` để dùng database đã có. Không đưa file `.env`
chứa secret thật lên Git; `.env.example` là mẫu cấu hình để chia sẻ.

## Khởi tạo database

```powershell
alembic upgrade head
python -m scripts.seed
```

Seed có thể chạy nhiều lần mà không tạo dữ liệu mẫu trùng. Mật khẩu tài khoản mẫu là
`ChangeMe123!` và chỉ dùng trong môi trường phát triển.

## Chạy ứng dụng

```powershell
uvicorn app.main:app --reload
```

- Swagger UI: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/health>
- Database health check: <http://127.0.0.1:8000/health/database>

## Authentication API

- `POST /auth/register`: đăng ký bằng JSON `email`, `full_name`, `password`.
- `POST /auth/login`: OAuth2 form; nhập email vào trường `username` và mật khẩu vào `password`.
- `POST /auth/refresh`: đổi refresh token lấy cặp token mới.
- `GET /users/me`: xem hồ sơ bằng access token.
- `GET /users`: chỉ ADMIN; hỗ trợ `search`, `is_active`, `offset`, `limit`.

Access và refresh token dùng hai signing key độc lập. Access payload có `sub`,
`email`, `role`, `type`, `iat`, `exp`; refresh payload chỉ có `sub`, `type`, `exp`.

Tài khoản seed dùng để demo (chỉ dùng trong môi trường phát triển):

```text
admin@club.example.com  / ChangeMe123!  (ADMIN)
member@club.example.com / ChangeMe123!  (USER)
an@club.example.com     / ChangeMe123!  (USER)
binh@club.example.com   / ChangeMe123!  (USER)
chi@club.example.com    / ChangeMe123!  (USER)
dung@club.example.com   / ChangeMe123!  (USER)
```

Trong Swagger, gọi `/auth/login`, sao chép `access_token`, sau đó bấm nút
**Authorize** và nhập token để gọi các endpoint được bảo vệ.

## Kiểm thử

```powershell
pytest
```

## Cấu trúc chính

```text
app/
|-- core/          # cấu hình và xử lý lỗi
|-- db/            # engine, session và dependency get_db
|-- dependencies/  # dependency dùng lại giữa các router
|-- models/        # SQLAlchemy models
|-- routers/       # FastAPI routers
|-- schemas/       # Pydantic request/response schemas
|-- services/      # nghiệp vụ và truy vấn dữ liệu
`-- utils/         # helper dùng chung
alembic/           # database migrations
scripts/           # script seed dữ liệu demo
tests/             # automated tests
```

Kịch bản trình bày chi tiết cho Tiết 2 nằm trong `docs/TIET_2_DEMO.md`.
Kịch bản trình bày chi tiết cho Tiết 3 nằm trong `docs/TIET_3_DEMO.md`.
Dữ liệu và tài khoản test Tiết 3 nằm trong `docs/DU_LIEU_TEST_TIET_3.md`.
Chuẩn response sáu trường nằm trong `docs/RESPONSE_FORMAT.md`.
