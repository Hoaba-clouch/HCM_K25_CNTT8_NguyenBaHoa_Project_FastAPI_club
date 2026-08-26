from app.schemas.common import ErrorResponse


ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Yêu cầu hoặc nghiệp vụ không hợp lệ"},
    401: {"model": ErrorResponse, "description": "Thiếu hoặc sai thông tin xác thực"},
    403: {"model": ErrorResponse, "description": "Người dùng không có quyền thực hiện"},
    404: {"model": ErrorResponse, "description": "Không tìm thấy tài nguyên"},
    413: {"model": ErrorResponse, "description": "File upload vượt quá dung lượng cho phép"},
    422: {"model": ErrorResponse, "description": "Dữ liệu đầu vào không hợp lệ"},
    500: {"model": ErrorResponse, "description": "Lỗi hệ thống không mong đợi"},
}


OPENAPI_TAGS = [
    {"name": "System", "description": "Kiểm tra trạng thái API và kết nối database."},
    {"name": "Authentication", "description": "Đăng ký, đăng nhập và cấp lại token."},
    {"name": "Users", "description": "Hồ sơ cá nhân và quản trị người dùng."},
    {"name": "Clubs", "description": "Quản lý câu lạc bộ và thành viên."},
    {
        "name": "Club activities",
        "description": "Quản lý hoạt động, giao việc, workflow, tìm kiếm và phân trang.",
    },
    {
        "name": "Activity collaboration",
        "description": "Bình luận và file đính kèm cho hoạt động câu lạc bộ.",
    },
    {"name": "Demo errors", "description": "Endpoint hỗ trợ kiểm tra response lỗi khi phát triển."},
]
