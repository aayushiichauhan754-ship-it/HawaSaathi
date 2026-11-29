"""FastAPI application entrypoint for HawaSaathi."""

import logging
from pathlib import Path
from typing import Dict, Optional, Union
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import URL, Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.routes import router as api_router
from app.core.config import Settings, get_settings
from app.core.security import safe_error_detail, sanitize_request_id

logger = logging.getLogger(__name__)

FRONTEND_DIST_PARENT_LEVEL = 2
FRONTEND_DIST_DIR = Path(__file__).resolve().parents[FRONTEND_DIST_PARENT_LEVEL] / "frontend" / "dist"
HTTP_STATUS_NOT_FOUND = 404
HTTP_STATUS_INTERNAL_ERROR = 500
REDIRECT_STATUS_TEMPORARY = 307
HTTP_PORT = 80
HTTPS_PORT = 443
HSTS_MAX_AGE_SECONDS = 31536000
LOCAL_HEALTH_PATH = "/api/v1/health"
LOCAL_HEALTH_HOSTS = ("127.0.0.1", "localhost")

SECURITY_HEADERS: Dict[str, str] = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "object-src 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "0",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(self)",
    "Strict-Transport-Security": f"max-age={HSTS_MAX_AGE_SECONDS}; includeSubDomains",
}


class SecurityHeadersMiddleware:
    """Attach hardened HTTP security headers to every HTTP response."""

    def __init__(self, app: ASGIApp) -> None:
        """Store the wrapped ASGI application.

        Args:
            app: Downstream ASGI callable.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Inject configured security headers onto outbound HTTP responses.

        Args:
            scope: ASGI connection scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def _send_with_security_headers(message: Message) -> None:
            """Attach security headers before dispatching ``http.response.start``.

            Args:
                message: Outbound ASGI event dictionary.
            """
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for header_name, header_value in SECURITY_HEADERS.items():
                    headers[header_name] = header_value
            await send(message)

        await self.app(scope, receive, _send_with_security_headers)


class RequestIDMiddleware:
    """Attach a validated or generated X-Request-ID header for request tracing."""

    def __init__(self, app: ASGIApp) -> None:
        """Store the wrapped ASGI application.

        Args:
            app: Downstream ASGI callable.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Propagate or generate a safe ``X-Request-ID`` header per HTTP request.

        Args:
            scope: ASGI connection scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        req_headers = Headers(scope=scope)
        request_id = sanitize_request_id(req_headers.get("x-request-id")) or str(uuid.uuid4())
        scope.setdefault("state", {})["request_id"] = request_id

        async def _send_with_request_id(message: Message) -> None:
            """Write ``X-Request-ID`` onto ``http.response.start`` events.

            Args:
                message: Outbound ASGI event dictionary.
            """
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id
            await send(message)

        await self.app(scope, receive, _send_with_request_id)


def _build_https_redirect_url(scope: Scope) -> str:
    """Build an HTTPS equivalent URL for plain HTTP requests.

    Args:
        scope: ASGI HTTP request scope.

    Returns:
        Redirect target URL string using the ``https`` scheme.
    """
    url = URL(scope=scope)
    netloc = url.hostname or ""
    if url.port and url.port not in (HTTP_PORT, HTTPS_PORT):
        netloc = f"{netloc}:{url.port}"
    return str(url.replace(scheme="https", netloc=netloc))


class ProductionHTTPSRedirectMiddleware:
    """Redirect plain HTTP requests to HTTPS in production, preserving local health checks."""

    def __init__(self, app: ASGIApp) -> None:
        """Store the wrapped ASGI application.

        Args:
            app: Downstream ASGI callable.
        """
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Enforce HTTPS redirects in production except on local health probes.

        Args:
            scope: ASGI connection scope.
            receive: ASGI receive callable.
            send: ASGI send callable.
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        forwarded_proto = headers.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        scheme = forwarded_proto or scope.get("scheme", "http")
        path = scope.get("path", "")
        host = headers.get("host", "").split(":")[0].strip().lower()

        is_local_health = path == LOCAL_HEALTH_PATH and host in LOCAL_HEALTH_HOSTS
        if scheme != "https" and not is_local_health:
            response = RedirectResponse(
                url=_build_https_redirect_url(scope),
                status_code=REDIRECT_STATUS_TEMPORARY,
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


def _configure_logging() -> None:
    """Configure root Python logging if no handlers are registered yet."""
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        )


def _configure_middleware(application: FastAPI, settings: Settings) -> None:
    """Attach CORS, production HTTPS redirect, security headers, and request ID middlewares.

    Args:
        application: FastAPI application instance being configured.
        settings: Active runtime settings object.
    """
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )

    if settings.is_production and settings.force_https_in_production:
        application.add_middleware(ProductionHTTPSRedirectMiddleware)

    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestIDMiddleware)


def _register_exception_handlers(application: FastAPI) -> None:
    """Register global exception handler returning sanitized error details.

    Args:
        application: FastAPI application instance being configured.
    """

    @application.exception_handler(Exception)
    async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Convert unexpected exceptions into sanitized 500 JSON responses.

        Args:
            request: Incoming FastAPI request context.
            exc: Raised exception caught at the application boundary.

        Returns:
            JSON response containing sanitized error details and request trace ID.
        """
        detail = safe_error_detail(exc)
        req_id = getattr(request.state, "request_id", None)
        logger.error("Unhandled server exception [request_id=%s]: %s", req_id, detail)
        return JSONResponse(
            status_code=HTTP_STATUS_INTERNAL_ERROR,
            content={
                "error": "Internal server error",
                "detail": detail,
                "request_id": req_id,
            },
        )


def _resolve_spa_response(full_path: str) -> Union[FileResponse, JSONResponse]:
    """Resolve static SPA asset responses or fall back to ``index.html``.

    Args:
        full_path: Relative request path outside API routes.

    Returns:
        ``FileResponse`` for valid SPA assets/routes or 404 JSON for missing API paths.
    """
    if full_path.startswith("api/"):
        return JSONResponse(status_code=HTTP_STATUS_NOT_FOUND, content={"detail": "Not found"})
    candidate = (FRONTEND_DIST_DIR / full_path).resolve()
    if full_path and candidate.is_file() and FRONTEND_DIST_DIR.resolve() in candidate.parents:
        return FileResponse(str(candidate))
    return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))


def _mount_spa_routes(application: FastAPI) -> None:
    """Serve compiled React SPA assets in unified deployments when built dist exists.

    Args:
        application: FastAPI application instance being configured.
    """
    if not (FRONTEND_DIST_DIR.is_dir() and (FRONTEND_DIST_DIR / "index.html").is_file()):
        return

    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.is_dir():
        application.mount("/assets", StaticFiles(directory=str(assets_dir)), name="static-assets")

    @application.get("/{full_path:path}", include_in_schema=False, response_model=None)
    async def _serve_spa(full_path: str) -> Union[FileResponse, JSONResponse]:
        """Delegate catch-all non-API routes to the SPA asset resolver.

        Args:
            full_path: Relative request path outside API routes.

        Returns:
            Matching static file response or SPA entrypoint HTML.
        """
        return _resolve_spa_response(full_path)


def create_app(settings: Optional[Settings] = None) -> FastAPI:
    """Construct and configure the HawaSaathi FastAPI application.

    Args:
        settings: Optional explicit :class:`Settings` override for testing or custom runs.

    Returns:
        Configured FastAPI application instance ready to serve requests.
    """
    _configure_logging()
    resolved_settings = settings or get_settings()
    application = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "HawaSaathi — AI-Powered Urban Air Quality Companion API. "
            "Combines Open-Meteo air quality/weather forecasts, Indian NAQI classification, "
            "Gemini-powered adaptive planning, and transparent emission calculations."
        ),
        docs_url=None if resolved_settings.is_production else "/docs",
        redoc_url=None if resolved_settings.is_production else "/redoc",
        openapi_url=None if resolved_settings.is_production else "/openapi.json",
    )

    _configure_middleware(application, resolved_settings)
    _register_exception_handlers(application)
    application.include_router(api_router)
    _mount_spa_routes(application)
    return application


app = create_app()
