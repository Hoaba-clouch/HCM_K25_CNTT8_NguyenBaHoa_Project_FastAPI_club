from fastapi import FastAPI

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.openapi import ERROR_RESPONSES, OPENAPI_TAGS
from app.routers.activities import router as activities_router
from app.routers.activity_extras import router as activity_extras_router
from app.routers.demo import router as demo_router
from app.routers.auth import router as auth_router
from app.routers.clubs import router as clubs_router
from app.routers.health import router as health_router
from app.routers.users import router as users_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        debug=settings.debug,
        description=(
            "API quản lý câu lạc bộ sinh viên: xác thực, thành viên, "
            "câu lạc bộ và hoạt động."
        ),
        openapi_tags=OPENAPI_TAGS,
        responses=ERROR_RESPONSES,
    )
    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(users_router)
    app.include_router(clubs_router)
    app.include_router(activities_router)
    app.include_router(activity_extras_router)
    if settings.app_env == "development":
        app.include_router(demo_router)
    return app


app = create_app()
