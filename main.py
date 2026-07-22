from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
from database import get_engine, close_tunnel
from routers import patrons, catalog, library
from auth import require_api_key
from middleware.rate_limit import RateLimitMiddleware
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
    try:
        get_engine()
    except Exception as e:
        logger.warning("Could not establish initial DB connection on startup: %s", e)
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
    version="1.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── Middleware ─────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)

# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(patrons.router)
app.include_router(catalog.router)
app.include_router(library.router)


# ── Health check (no auth) ─────────────────────────────────────────────────────
@app.get("/health", tags=["Meta"], summary="Health check with DB ping")
def health():
    db_status = "disconnected"
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_status = "connected"
    except Exception as e:
        logger.error("DB health check ping failed: %s", e)
        db_status = f"unhealthy: {str(e)}"

    return {
        "status": "ok",
        "service": "LibAPI",
        "database": db_status
    }


# ── Root ───────────────────────────────────────────────────────────────────────
@app.get("/", tags=["Meta"], include_in_schema=False)
def root():
    return {
        "service": "LibAPI",
        "version": "1.1.0",
        "docs":    "/docs",
        "health":  "/health",
    }

