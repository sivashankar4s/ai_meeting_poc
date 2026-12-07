from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import evaluations, profiles, report, sessions, turns
from app.api.deps import ApiError
from app.config.settings import Settings, get_settings
from app.persistence.db import make_engine, make_session_factory
from app.sessions.livekit import LiveKitGateway
from app.telemetry.logging import setup_logging


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def create_app(settings: Settings | None = None, gateway=None, session_factory=None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging()
    app = FastAPI(title="AI Mock Interview POC")
    app.state.settings = settings
    app.state.gateway = gateway or LiveKitGateway(settings)
    app.state.session_factory = session_factory or make_session_factory(
        make_engine(settings.database_url)
    )
    app.add_middleware(
        CORSMiddleware, allow_origins=[settings.app_base_url],
        allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
    )

    @app.exception_handler(ApiError)
    async def api_error(_: Request, exc: ApiError):
        return error(exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError):
        return error(422, "invalid_request", "; ".join(e["msg"] for e in exc.errors()))

    app.include_router(profiles.router, prefix="/api/v1")
    app.include_router(sessions.router, prefix="/api/v1")
    app.include_router(turns.router, prefix="/api/v1")
    app.include_router(evaluations.router, prefix="/api/v1")
    app.include_router(report.router, prefix="/api/v1")
    return app
