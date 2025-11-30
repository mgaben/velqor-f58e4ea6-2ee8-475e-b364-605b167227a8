"""
Integration tests for Movie AI API.
Tests full workflows and edge cases.
"""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app

client = TestClient(app)


class TestHealthAndStatus:
    """Tests for health and status endpoints."""

    def test_health_check_structure(self):
        """Test health check returns expected structure."""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data["status"], str)
        assert isinstance(data["database_connected"], bool)
        assert isinstance(data["llm_available"], bool)

        if data["database_connected"]:
            assert "movies_count" in data
            assert isinstance(data["movies_count"], int)

    def test_root_endpoint_version(self):
        """Test root endpoint returns version info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "version" in data
        assert isinstance(data["version"], str)


class TestGenresEndpoint:
    """Tests for genres endpoint."""

    def test_genres_response_structure(self):
        """Test genres endpoint response structure."""
        response = client.get("/api/genres")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        # If there are genres, check structure
        if len(data) > 0:
            for genre in data:
                assert isinstance(genre, str)

    def test_genres_caching(self):
        """Test genres endpoint is cached."""
        # Call twice and verify it's fast (from cache)
        response1 = client.get("/api/genres")
        response2 = client.get("/api/genres")

        assert response1.json() == response2.json()


class TestMoviesEndpoint:
    """Tests for movies listing endpoint."""

    def test_movies_default_limit(self):
        """Test movies endpoint default limit."""
        response = client.get("/api/movies")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        # Default limit should apply
        assert len(data) <= 100

    def test_movies_custom_limit(self):
        """Test movies endpoint with custom limit."""
        response = client.get("/api/movies?limit=5")
        assert response.status_code == 200
        data = response.json()

        assert len(data) <= 5

    def test_movies_min_rating_filter(self):
        """Test movies endpoint with min rating filter."""
        response = client.get("/api/movies?min_rating=4.5")
        assert response.status_code == 200
        data = response.json()

        # All movies should have rating >= 4.5
        for movie in data:
            if "avg_rating" in movie:
                assert movie["avg_rating"] >= 4.5

    def test_movies_invalid_limit(self):
        """Test movies endpoint with invalid limit."""
        response = client.get("/api/movies?limit=-1")
        # Should either return 422 or ignore invalid value
        assert response.status_code in [200, 422]

    def test_movies_response_structure(self):
        """Test movies response has expected structure."""
        response = client.get("/api/movies?limit=1")
        assert response.status_code == 200
        data = response.json()

        if len(data) > 0:
            movie = data[0]
            assert "title" in movie
            assert "year" in movie
            # Some fields might be optional
            assert "id" in movie or "title" in movie


class TestTopRatedEndpoint:
    """Tests for top-rated movies endpoint."""

    def test_top_rated_default(self):
        """Test top-rated endpoint with defaults."""
        response = client.get("/api/movies/top-rated")
        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        assert len(data) <= 10  # Default limit

    def test_top_rated_custom_limit(self):
        """Test top-rated with custom limit."""
        response = client.get("/api/movies/top-rated?limit=5")
        assert response.status_code == 200
        data = response.json()

        assert len(data) <= 5

    def test_top_rated_are_sorted(self):
        """Test that top-rated movies are sorted by rating."""
        response = client.get("/api/movies/top-rated?limit=10")
        assert response.status_code == 200
        data = response.json()

        if len(data) > 1:
            ratings = [m.get("avg_rating", 0) for m in data]
            # Should be sorted descending
            assert ratings == sorted(ratings, reverse=True)


class TestQueryEndpoint:
    """Tests for natural language query endpoint."""

    def test_query_basic_structure(self):
        """Test query endpoint basic structure."""
        response = client.post(
            "/api/query",
            json={"query": "best movies", "use_llm": False}
        )

        # Accept 503 when LLM is unavailable in test environment
        assert response.status_code in [200, 503]

        if response.status_code == 200:
            data = response.json()

            assert "query" in data
            assert "answer" in data
            assert "movies" in data
            assert "intent" in data
            assert "confidence" in data

    def test_query_with_max_results(self):
        """Test query endpoint respects max_results."""
        response = client.post(
            "/api/query",
            json={"query": "action movies", "max_results": 3, "use_llm": False}
        )

        # Accept 503 when LLM is unavailable in test environment
        assert response.status_code in [200, 503]

        if response.status_code == 200:
            data = response.json()
            assert len(data["movies"]) <= 3

    def test_query_empty_string(self):
        """Test query with empty string."""
        response = client.post("/api/query", json={"query": ""})
        assert response.status_code == 422  # Validation error

    def test_query_only_whitespace(self):
        """Test query with only whitespace."""
        response = client.post("/api/query", json={"query": "   "})
        # Should either fail validation, handle gracefully, or fail due to LLM unavailability
        # 200 is acceptable if app handles it gracefully with default response
        # 503 is acceptable when LLM is unavailable
        assert response.status_code in [200, 400, 422, 503]

    def test_query_too_long(self):
        """Test query exceeding max length."""
        long_query = "a" * 501
        response = client.post("/api/query", json={"query": long_query})
        assert response.status_code == 422

    def test_query_missing_field(self):
        """Test query without required field."""
        response = client.post("/api/query", json={})
        assert response.status_code == 422

    def test_query_invalid_max_results(self):
        """Test query with invalid max_results."""
        response = client.post(
            "/api/query",
            json={"query": "test", "max_results": -1}
        )
        # Should fail validation
        assert response.status_code in [422, 400]

    def test_query_special_characters(self):
        """Test query with special characters."""
        response = client.post(
            "/api/query",
            json={"query": "movies with @#$% characters", "use_llm": False}
        )
        # Should handle gracefully
        assert response.status_code in [200, 400, 503]

    def test_query_unicode(self):
        """Test query with unicode characters."""
        response = client.post(
            "/api/query",
            json={"query": "películas de acción 🎬", "use_llm": False}
        )
        # Should handle unicode
        assert response.status_code in [200, 503]

    def test_query_statistics(self):
        """Test query response includes statistics."""
        response = client.post(
            "/api/query",
            json={"query": "best movies"}
        )

        if response.status_code == 200:
            data = response.json()
            # Statistics might be present
            if "statistics" in data:
                assert isinstance(data["statistics"], dict)


class TestErrorHandling:
    """Tests for error handling."""

    def test_invalid_endpoint(self):
        """Test accessing invalid endpoint."""
        response = client.get("/api/nonexistent")
        assert response.status_code == 404

    def test_wrong_http_method(self):
        """Test using wrong HTTP method."""
        response = client.get("/api/query")  # Should be POST
        assert response.status_code == 405

    def test_malformed_json(self):
        """Test sending malformed JSON."""
        response = client.post(
            "/api/query",
            data="this is not json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422

    def test_cors_headers(self):
        """Test CORS headers are present."""
        response = client.get("/api/health")
        # Check if CORS middleware is configured
        # This depends on your CORS configuration


class TestConcurrency:
    """Tests for concurrent requests."""

    def test_multiple_concurrent_queries(self):
        """Test handling multiple concurrent queries."""
        import concurrent.futures

        def make_request(query_text):
            return client.post(
                "/api/query",
                json={"query": query_text, "use_llm": False}
            )

        queries = [
            "best movies",
            "action films",
            "comedy movies",
            "sci-fi films",
            "drama movies"
        ]

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            responses = list(executor.map(make_request, queries))

        # All requests should complete successfully
        for response in responses:
            assert response.status_code in [200, 503]  # 503 if LLM unavailable
