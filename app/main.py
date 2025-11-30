from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import movies, query, health
from app.utils.logger import setup_logger
from app.utils.uvicorn_logger import setup_uvicorn_logging
from config.settings import API_TITLE, API_VERSION, API_DESCRIPTION

# Configure uvicorn logging BEFORE app initialization
setup_uvicorn_logging()

logger = setup_logger(__name__)

app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(movies.router, prefix="/api", tags=["Movies"])
app.include_router(query.router, prefix="/api", tags=["Query"])


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("Starting Movie AI API...")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("Shutting down Movie AI API...")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Welcome to Movie AI API",
        "docs": "/docs",
        "version": API_VERSION
    }
