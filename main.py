from fastapi import FastAPI, Depends
from contextlib import asynccontextmanager
from database import get_engine, close_tunnel
from routers import patrons, catalog, library
from auth import require_api_key
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — open SSH tunnel + DB pool
    logger.info("Starting up LibAPI...")
    get_engine()
    yield
    # Shutdown — close tunnel gracefully
    logger.info("Shutting down LibAPI...")
    close_tunnel()


app = FastAPI(
    title="LibAPI",
    description=(
        "REST API for the Koha library system (koha_library DB).\n\n"
        "All endpoints require an `X-API-Key` header.\n\n"
        "DB access is read-only — this API never modifies library data."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(patrons.router)
app.include_router(catalog.router)
app.include_router(library.router)


# ── Health check (no auth) ─────────────────────────────────────────────────────
@app.get("/health", tags=["Meta"], summary="Health check")
def health():
    return {"status": "ok", "service": "LibAPI"}


# ── Root ───────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Meta"], include_in_schema=False)
def root():
    return {
        "service": "LibAPI",
        "docs":    "/docs",
        "health":  "/health",
    }
