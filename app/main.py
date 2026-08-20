from fastapi import FastAPI

from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.routers.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        debug=settings.debug,
        description="API quản lý câu lạc bộ sinh viên.",
    )
    register_exception_handlers(app)
    app.include_router(health_router)
    return app


app = create_app()

