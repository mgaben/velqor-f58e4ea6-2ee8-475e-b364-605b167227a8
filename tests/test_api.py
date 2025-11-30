import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    """Test the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_health_endpoint():
    """Test the health check endpoint."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "database_connected" in data
    assert "llm_available" in data


def test_genres_endpoint():
    """Test the genres listing endpoint."""
    response = client.get("/api/genres")
    assert response.status_code == 200
    # Will be empty until database is populated
    assert isinstance(response.json(), list)


def test_movies_endpoint():
    """Test the movies listing endpoint."""
    response = client.get("/api/movies")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_movies_with_filters():
    """Test movies endpoint with filters."""
    response = client.get("/api/movies?limit=5&min_rating=4.0")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) <= 5


def test_top_rated_movies():
    """Test top-rated movies endpoint."""
    response = client.get("/api/movies/top-rated?limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) <= 10


def test_query_endpoint():
    """Test the natural language query endpoint."""
    query_data = {
        "query": "best action movies",
        "max_results": 5,
        "use_llm": False
    }
    response = client.post("/api/query", json=query_data)

    # Accept 503 when LLM is unavailable in test environment
    assert response.status_code in [200, 503]

    if response.status_code == 200:
        data = response.json()
        assert "query" in data
        assert "answer" in data
        assert "movies" in data
        assert "intent" in data


def test_query_endpoint_validation():
    """Test query endpoint with invalid data."""
    # Empty query should fail
    response = client.post("/api/query", json={"query": ""})
    assert response.status_code == 422

    # Query too long should fail
    long_query = "a" * 501
    response = client.post("/api/query", json={"query": long_query})
    assert response.status_code == 422
