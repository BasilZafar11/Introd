from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse


class ApiError(Exception):
    def __init__(self, status, code, message, headers=None):
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers


def database(request: Request):
    with request.app.state.session_factory() as session:
        yield session


def utc(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def error_response(request: Request, error: ApiError, fields=None):
    body = {"code": error.code, "message": error.message, "request_id": request.state.request_id}
    if fields:
        body["fields"] = fields
    return JSONResponse(body, status_code=error.status, headers=error.headers)


async def request_context(request: Request, call_next):
    request.state.request_id = str(uuid4())
    response = None
    if request.method in {"POST", "PUT", "PATCH"} and request.url.path.startswith("/api/"):
        limit = 2 * 1024 * 1024 + 65536 if request.url.path == "/api/v1/profile/resume/preview" else 96 * 1024
        # Consume at most the route's limit before Starlette parses forms or JSON.
        parts = bytearray()
        async for chunk in request.stream():
            if len(parts) + len(chunk) > limit:
                response = error_response(request, ApiError(413, "body_too_large", "The request is too large."))
                break
            parts.extend(chunk)
        if response is None:
            request._body = bytes(parts)
    if response is None:
        response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
