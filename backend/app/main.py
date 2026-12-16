"""FastAPI application entry point for NovaDroid Backend."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .api import (
    routes_automation,
    routes_chat,
    routes_health,
    routes_memory,
    routes_models,
    routes_projects,
    routes_screen,
    routes_system,
    routes_ws,
)
from .config import get_settings
from .db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Hybrid AI, RAG Memory, Screen Intelligence, and Automation Backend for NovaDroid.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(routes_health.router)
    app.include_router(routes_chat.router)
    app.include_router(routes_memory.router)
    app.include_router(routes_screen.router)
    app.include_router(routes_automation.router)
    app.include_router(routes_models.router)
    app.include_router(routes_projects.router)
    app.include_router(routes_system.router)
    app.include_router(routes_ws.router)
    return app


app = create_app()
