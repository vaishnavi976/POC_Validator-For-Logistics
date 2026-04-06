import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.database.db import engine
from app.database import models
from app.api.routes import router

# ── Logging configuration ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Lifespan handler (startup / shutdown) ─────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables and upload directory if they don't exist.
    logger.info("Creating database tables (if not already present)…")
    models.Base.metadata.create_all(bind=engine)

    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directory ready: %s", upload_dir.resolve())

    logger.info("POC Validation API is ready.")
    yield
    # Shutdown: nothing special needed.
    logger.info("POC Validation API shutting down.")


# ── Application factory ───────────────────────────────────────────────────────
app = FastAPI(
    title="POC Validation System",
    description=(
        "Accepts image uploads and validates them against a database of known "
        "docket numbers using blur detection and OCR."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1", tags=["POC Validation"])


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "service": "POC Validation API"}
