import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.agents.definitions import AGENT_DEFINITIONS
from app.api.v1 import ai_tools_reports, auth, findings_surface, ops, projects_assessments
from app.api.ws import router as ws_router
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal
from app.core.logging import configure_logging
from app.core.rate_limit import rate_limiter
from app.models.execution import Agent, Tool
from app.orchestrator.state_machine import recover_interrupted_executions
from app.tools.registry import tool_registry

logger = logging.getLogger("hackergpt")


async def _seed_catalogs() -> None:
    async with AsyncSessionLocal() as db:
        for adef in AGENT_DEFINITIONS:
            exists = (await db.execute(select(Agent).where(Agent.agent_key == adef["agent_key"]))).scalar_one_or_none()
            if exists is None:
                db.add(Agent(**adef))
        for tdata in tool_registry.list_with_status():
            existing_t = (await db.execute(select(Tool).where(Tool.tool_id == tdata["tool_id"]))).scalar_one_or_none()
            if existing_t is None:
                db.add(
                    Tool(
                        tool_id=tdata["tool_id"],
                        name=tdata["name"],
                        category=tdata["category"],
                        version=tdata["version"],
                        description=tdata["description"],
                        installed=tdata["installed"],
                        install_status=tdata["install_status"],
                        risk_level=tdata["risk_level"],
                        requires_approval=tdata["requires_approval"],
                        timeout_seconds=tdata["timeout_seconds"],
                    )
                )
            else:
                existing_t.installed = tdata["installed"]
                existing_t.install_status = tdata["install_status"]
                existing_t.version = tdata["version"]
        await db.commit()
        recovered = await recover_interrupted_executions(db)
        if any(recovered.values()):
            logger.info("Recovered interrupted executions on startup", extra={"event": str(recovered)})


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.LOG_LEVEL)
    try:
        await _seed_catalogs()
    except Exception as exc:
        logger.warning("Startup catalog seed skipped (run alembic upgrade head first): %s", exc)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="HackerGPT API",
        version=settings.APP_VERSION,
        docs_url=None if settings.is_production else "/api/v1/docs",
        openapi_url=None if settings.is_production else "/api/v1/openapi.json",
        redoc_url=None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Request-ID"],
    )

    @app.middleware("http")
    async def security_and_rate_limit(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        path = request.url.path
        ip = request.client.host if request.client else "unknown"

        if settings.APP_ENV != "testing":
            if path.startswith("/api/v1/auth/login") or path.startswith("/api/v1/auth/register"):
                ok, retry = await rate_limiter.check(f"auth:{ip}", settings.AUTH_RATE_LIMIT_PER_MIN, 60)
                if not ok:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many authentication requests.", "retry_after": retry},
                    )
            elif path.startswith("/api/v1/") and not path.startswith("/api/v1/health"):
                ok, retry = await rate_limiter.check(f"api:{ip}", settings.API_RATE_LIMIT_PER_MIN, 60)
                if not ok:
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "API rate limit exceeded.", "retry_after": retry},
                    )

        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response

    api_v1 = APIRouter(prefix="/api/v1")
    api_v1.include_router(auth.router)
    api_v1.include_router(projects_assessments.router)
    api_v1.include_router(findings_surface.router)
    api_v1.include_router(ai_tools_reports.router)
    api_v1.include_router(ops.router)

    app.include_router(api_v1)
    app.include_router(ws_router)
    return app


app = create_app()
