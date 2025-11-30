"""
Pytest configuration and fixtures.
"""

import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def mock_llm_response():
    """Create a mock LLM response."""
    mock_response = Mock()
    mock_response.content = "This is a test response"
    mock_response.usage_metadata = {"input_tokens": 100, "output_tokens": 50}
    return mock_response


@pytest.fixture
def sample_movie_data():
    """Create sample movie data for testing."""
    return [
        {
            "id": 1,
            "title": "The Shawshank Redemption",
            "year": 1994,
            "avg_rating": 4.5,
            "rating_count": 1000,
            "genres": ["Crime", "Drama"],
        },
        {
            "id": 2,
            "title": "The Godfather",
            "year": 1972,
            "avg_rating": 4.4,
            "rating_count": 900,
            "genres": ["Crime", "Drama"],
        },
        {
            "id": 3,
            "title": "The Dark Knight",
            "year": 2008,
            "avg_rating": 4.3,
            "rating_count": 850,
            "genres": ["Action", "Crime", "Drama"],
        },
    ]


@pytest.fixture
def sample_query_state():
    """Create a sample LangGraph state for testing."""
    from app.services.llm_service_langgraph import MovieQueryState

    return MovieQueryState(
        query="What are the best movies?",
        movies_data=[],
        intent="general",
        confidence=0.5,
        analysis="",
        response="",
        metadata={},
        max_results=10,
        extracted_entities={},
        statistics={
            "components": {},
            "total_tokens": {"input": 0, "output": 0, "total": 0},
            "total_runtime_ms": 0,
        },
    )


@pytest.fixture(autouse=True)
def reset_cache():
    """Reset LRU caches before each test."""
    from app.utils.queries import get_all_genres, get_top_rated_movies

    get_top_rated_movies.cache_clear()
    get_all_genres.cache_clear()

    yield

    # Cleanup after test
    get_top_rated_movies.cache_clear()
    get_all_genres.cache_clear()


@pytest.fixture
def mock_redis_client():
    """Create a mock Redis client."""
    mock_client = Mock()
    mock_client.ping.return_value = True
    mock_client.keys.return_value = []
    mock_client.flushdb.return_value = True
    return mock_client


@pytest.fixture
def mock_opensearch_client():
    """Create a mock OpenSearch client."""
    mock_client = Mock()
    mock_client.ping.return_value = True
    mock_client.indices.exists.return_value = True
    return mock_client


@pytest.fixture
def test_env_vars(monkeypatch):
    """Set up test environment variables."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-3.5-turbo")
    monkeypatch.setenv("LOG_LEVEL", "INFO")
    monkeypatch.setenv("ENABLE_SEMANTIC_CACHE", "false")


@pytest.fixture(scope="session")
def test_database_path():
    """Provide test database path."""
    return Path(__file__).parent.parent / "data" / "movies.db"


# Markers for categorizing tests
def pytest_configure(config):
    """Configure custom pytest markers."""
    config.addinivalue_line(
        "markers", "integration: marks tests as integration tests (slow)"
    )
    config.addinivalue_line("markers", "unit: marks tests as unit tests (fast)")
    config.addinivalue_line(
        "markers", "requires_llm: marks tests that require LLM access"
    )
    config.addinivalue_line("markers", "requires_db: marks tests that require database")
    config.addinivalue_line("markers", "requires_redis: marks tests that require Redis")
