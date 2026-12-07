from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from starlette.exceptions import HTTPException

from . import auth, directory, drafts, profiles
from .db import connect
from .http import ApiError, error_response, request_context
from .settings import Settings


def create_app(settings: Settings | None = None):
    settings = settings or Settings.from_env()
    engine = connect(settings.database_url)

    @asynccontextmanager
    async def lifespan(_app):
        yield
        engine.dispose()

    app = FastAPI(title="Introd backend", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
    app.middleware("http")(request_context)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.origins, allow_methods=["GET", "POST", "PUT", "PATCH"],
        allow_headers=["Authorization", "Content-Type"], expose_headers=["X-Request-ID"],
    )

    @app.exception_handler(ApiError)
    async def api_error(request: Request, error: ApiError):
        return error_response(request, error)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        fields = [{"field": ".".join(map(str, issue["loc"])), "message": issue["msg"]} for issue in error.errors()]
        return error_response(request, ApiError(422, "validation_failed", "Check the submitted fields."), fields)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException):
        return error_response(request, ApiError(error.status_code, "http_error", str(error.detail), error.headers))

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, _error: SQLAlchemyError):
        return error_response(request, ApiError(503, "database_unavailable", "Saved data is temporarily unavailable."))

    @app.get("/health/live")
    def live():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            if not inspect(connection).has_table("alembic_version"):
                raise ApiError(503, "schema_not_ready", "Apply database migrations.")
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            if revision != "0002_founder_sources":
                raise ApiError(503, "schema_not_ready", "Apply database migrations.")
        return {"status": "ready"}

    for router in (auth.router, profiles.router, directory.router, drafts.router):
        app.include_router(router, prefix="/api/v1")
    return app
