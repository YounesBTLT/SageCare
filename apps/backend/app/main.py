"""Point d'entrée ASGI de SageCare."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.backend.app.api.v1.endpoints.health import health
from apps.backend.app.api.v1.router import api_router
from apps.backend.app.core.config import settings
from apps.backend.app.core.exceptions import install_exception_handlers
from apps.backend.app.core.logging import configure_logging


configure_logging(settings.debug)
LOGGER = logging.getLogger("sagecare")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    LOGGER.info(
        "Démarrage de %s version %s (%s)",
        settings.app_name,
        settings.app_version,
        settings.environment,
    )
    yield
    LOGGER.info("Arrêt de %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API de support et de consultation des connaissances SageCare.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_api_route("/health", health, methods=["GET"], tags=["Health"])
app.include_router(api_router, prefix=settings.api_v1_prefix)
install_exception_handlers(app)
