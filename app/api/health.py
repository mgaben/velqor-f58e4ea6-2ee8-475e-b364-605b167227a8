from fastapi import APIRouter
from app.models.schemas import HealthResponse
from app.models.database import get_db_connection
from app.services.llm_service_langgraph import is_llm_available
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    Returns the status of the API, database connection, and LLM availability.
    """
    try:
        # Check database connection
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM movies")
            movies_count = cursor.fetchone()[0]

        database_connected = True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        database_connected = False
        movies_count = 0

    # Check LLM availability
    llm_available = is_llm_available()

    return HealthResponse(
        status="healthy" if database_connected else "unhealthy",
        database_connected=database_connected,
        movies_count=movies_count,
        llm_available=llm_available
    )
