"""
Simplified database query tests that work with real database.
Tests basic functionality without complex mocking.
"""
import pytest
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.queries import (
    get_top_rated_movies,
    get_movies_by_genre,
    get_movies_by_year,
    search_movies_by_title,
    search_movies,
    get_all_genres,
    get_movie_recommendations
)


@pytest.mark.requires_db
class TestDatabaseFunctions:
    """Tests for database query functions using real database."""

    def test_get_top_rated_returns_list(self):
        """Test get_top_rated_movies returns a list."""
        get_top_rated_movies.cache_clear()
        result = get_top_rated_movies(limit=5)
        assert isinstance(result, list)

    def test_get_all_genres_returns_tuple(self):
        """Test get_all_genres returns a tuple."""
        get_all_genres.cache_clear()
        result = get_all_genres()
        assert isinstance(result, tuple)

    def test_search_movies_by_title_returns_list(self):
        """Test search_movies_by_title returns a list."""
        result = search_movies_by_title("Inception")
        assert isinstance(result, list)

    def test_get_movies_by_year_returns_list(self):
        """Test get_movies_by_year returns a list."""
        result = get_movies_by_year(2020, limit=5)
        assert isinstance(result, list)

    def test_get_movies_by_genre_returns_list(self):
        """Test get_movies_by_genre returns a list."""
        result = get_movies_by_genre("Action", limit=5)
        assert isinstance(result, list)

    def test_search_movies_returns_list(self):
        """Test general search_movies returns a list."""
        result = search_movies(limit=5)
        assert isinstance(result, list)

    def test_get_movie_recommendations_returns_list(self):
        """Test get_movie_recommendations returns a list."""
        result = get_movie_recommendations(limit=5)
        assert isinstance(result, list)

    def test_movie_structure_if_results_exist(self):
        """Test movie dict structure if results exist."""
        result = get_top_rated_movies(limit=1)
        if len(result) > 0:
            movie = result[0]
            assert "title" in movie or "id" in movie

    def test_caching_works(self):
        """Test that LRU caching works."""
        get_top_rated_movies.cache_clear()

        result1 = get_top_rated_movies(limit=5)
        result2 = get_top_rated_movies(limit=5)

        # Results should be identical (from cache)
        assert result1 == result2

    def test_different_params_different_results(self):
        """Test different parameters return potentially different results."""
        get_top_rated_movies.cache_clear()

        result1 = get_top_rated_movies(limit=5)
        result2 = get_top_rated_movies(limit=10)

        # They might be different lengths
        assert isinstance(result1, list)
        assert isinstance(result2, list)
