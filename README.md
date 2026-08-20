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
