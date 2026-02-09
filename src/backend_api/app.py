"""Backend API - Public REST interface for RAVEN scanning."""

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
        title="RAVEN Security Scanner API",
        description="Distributed security scanning and vulnerability remediation",
        version="2.0.0",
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

    # Register all agents on startup (Phase 5-6)
    @app.on_event("startup")
    async def startup_event():
        """Initialize agent registry and register all agents."""
        try:
            from src.common.agents.implementations import register_all_agents
            register_all_agents()
            logger.info("✅ Agent registry initialized with all built-in agents")
        except Exception as e:
            logger.error(f"Failed to initialize agent registry: {e}", exc_info=True)

    logger.info("✅ Backend API initialized")
    return app


app = create_app()
