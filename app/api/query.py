from fastapi import APIRouter, HTTPException

from app.models.schemas import QueryRequest, QueryResponse
from app.services.llm_service_langgraph import generate_response_with_langgraph
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()


@router.post("/query", response_model=QueryResponse)
async def query_movies(request: QueryRequest):
    """
    Ask natural language questions about movies.

    This endpoint uses LangGraph workflow with LLM-powered processing to:
    - Detect query intent intelligently
    - Extract entities (genre, year, title, ratings)
    - Retrieve relevant movies from database
    - Generate conversational AI responses

    Examples:
    - "What are the best action movies from 2020?"
    - "Recommend me some comedy movies"
    - "Tell me about Inception"
    - "Find movies with high ratings"

    The response includes:
    - A natural language answer (LLM-generated)
    - A list of relevant movies
    - The identified intent and confidence score
    """
    try:
        logger.info(f"Received query: {request.query}")

        # Use LangGraph for complete query processing
        logger.info("Processing query with LangGraph workflow")
        # LangGraph handles: intent detection → entity extraction → movie retrieval → response generation
        result = generate_response_with_langgraph(
            query=request.query,
            movies_data=None,  # Let workflow retrieve movies
            intent="general",  # Will be detected by workflow
            confidence=0.5,  # Will be determined by workflow
            max_results=request.max_results,  # Pass through user's limit
        )

        return QueryResponse(
            query=request.query,
            answer=result["response"],
            movies=result["movies"],
            intent=result["intent"],
            confidence=result["confidence"],
            statistics=result.get("statistics", {}),
        )

    except HTTPException:
        # Re-raise HTTP exceptions as-is
        raise
    except Exception as e:
        logger.error(f"Error processing query: {e}")
        # Any error in LangGraph workflow = service unavailable
        raise HTTPException(status_code=503, detail=f"Service unavailable: {str(e)}")
