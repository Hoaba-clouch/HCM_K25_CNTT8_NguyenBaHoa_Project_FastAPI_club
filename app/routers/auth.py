from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.responses import success_response
from app.core.security import create_access_token, create_refresh_token, decode_refresh_token
from app.db.database import get_db
from app.models.user import User
from app.schemas.auth import RefreshTokenRequest, TokenResponse
from app.schemas.common import ApiResponse
from app.schemas.user import UserCreate, UserResponse
from app.services.auth import authenticate_user, create_user, get_user_by_email, normalize_email
from app.services.rate_limit import login_rate_limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])


def build_token_response(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(
            {
                "sub": str(user.id),
                "email": user.email,
                "role": user.role.value,
            }
        ),
        refresh_token=create_refresh_token({"sub": str(user.id)}),
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post(
    "/register",
    response_model=ApiResponse[UserResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký tài khoản",
)
def register(data: UserCreate, db: Session = Depends(get_db)) -> dict:
    if get_user_by_email(db, str(data.email)) is not None:
        raise HTTPException(status_code=400, detail="Email đã được sử dụng")
    try:
        user = create_user(db, data)
        return success_response(user, "Đăng ký tài khoản thành công", status.HTTP_201_CREATED)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email đã được sử dụng") from exc


def authenticate_login(
    request: Request,
    form_data: OAuth2PasswordRequestForm,
    db: Session,
) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{normalize_email(form_data.username)}"
    login_rate_limiter.check(rate_key)

    user = authenticate_user(db, form_data.username, form_data.password)
    if user is None:
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không chính xác",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        login_rate_limiter.record_failure(rate_key)
        raise HTTPException(status_code=403, detail="Tài khoản đã bị vô hiệu hóa")

    login_rate_limiter.reset(rate_key)
    return build_token_response(user)


@router.post("/login", response_model=ApiResponse[TokenResponse], summary="Đăng nhập và nhận JWT")
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> dict:
    tokens = authenticate_login(request, form_data, db)
    return success_response(tokens, "Đăng nhập thành công")


@router.post("/token", response_model=TokenResponse, include_in_schema=False)
def oauth2_token(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    return authenticate_login(request, form_data, db)


@router.post("/refresh", response_model=ApiResponse[TokenResponse], summary="Cấp lại access token")
def refresh_token(data: RefreshTokenRequest, db: Session = Depends(get_db)) -> dict:
    payload = decode_refresh_token(data.refresh_token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Refresh token không hợp lệ") from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Người dùng không tồn tại")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Tài khoản đã bị vô hiệu hóa")
    return success_response(build_token_response(user), "Cấp lại token thành công")
