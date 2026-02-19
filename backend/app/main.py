import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.common.settings import get_settings
from app.routers import documents


def _configure_logging(debug: bool = False) -> None:
    """Set up structured logging for the application."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    # Quiet noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    settings = get_settings()
    _configure_logging(settings.debug)
    # Ensure upload directory exists
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    logger.info("Application started — upload_dir=%s", settings.upload_dir)
    yield
    logger.info("Application shutting down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        summary="AI-powered document review API",
        description=(
            "Upload PDF documents, extract their content using a vision LLM, "
            "and review them for grammar, style, and consistency issues "
            "using specialised AI agents.\n\n"
            "## Workflow\n\n"
            "1. **Upload** a PDF via `POST /api/documents/upload`\n"
            "2. **Retrieve** the extracted markdown via `GET /api/documents/{document_id}`\n"
            "3. **Review** the document via `POST /api/documents/{document_id}/review`\n"
        ),
        openapi_tags=[
            {
                "name": "documents",
                "description": "Upload, retrieve, and review PDF documents.",
            },
            {
                "name": "health",
                "description": "Application health checks.",
            },
        ],
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(documents.router)

    @app.get(
        "/api/health",
        tags=["health"],
        summary="Health check",
        response_description="Application health status.",
    )
    async def health_check():
        """Return a simple health-check response to verify the API is running."""
        return {"status": "ok"}

    return app


app = create_app()
