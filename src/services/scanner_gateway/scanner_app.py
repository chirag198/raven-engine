"""Scanner Gateway - Distributed scan executor."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.backend_api.routes import router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure FastAPI application.

    Returns:
        Configured FastAPI application.
    """
    app = FastAPI(
        title="RAVEN Scanner Gateway",
        description="Distributed security scanning executor",
        version="1.0.0",
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routes
    app.include_router(router)

    logger.info("✅ Scanner Gateway initialized")
    return app


app = create_app()
