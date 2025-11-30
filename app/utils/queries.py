from typing import List, Dict, Optional, Any
from functools import lru_cache
from app.models.database import get_db_connection
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# Cache configuration
# LRU cache for database queries - stores recent query results in memory
# maxsize=256 means we cache up to 256 different query combinations
DB_CACHE_SIZE = 256


def get_movie_by_id(movie_id: int) -> Optional[Dict[str, Any]]:
    """Get a movie by its ID with all related data."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, title, year, overview, director, imdb_id, tmdb_id,
                   avg_rating, rating_count, created_at
            FROM movies
            WHERE id = ?
        """, (movie_id,))

        row = cursor.fetchone()
        if not row:
            return None

        movie = dict(row)

        # Get genres
        cursor.execute("""
            SELECT g.name
            FROM genres g
            JOIN movie_genres mg ON g.id = mg.genre_id
            WHERE mg.movie_id = ?
        """, (movie_id,))
        movie['genres'] = [row[0] for row in cursor.fetchall()]

        # Get cast
        cursor.execute("""
            SELECT c.id, c.name, mc.character_name, mc.cast_order
            FROM cast_members c
            JOIN movie_cast mc ON c.id = mc.cast_id
            WHERE mc.movie_id = ?
            ORDER BY mc.cast_order
        """, (movie_id,))
        movie['cast'] = [
            {
                'id': row[0],
                'name': row[1],
                'character_name': row[2],
                'cast_order': row[3]
            }
            for row in cursor.fetchall()
        ]

        return movie


def search_movies(
    title: Optional[str] = None,
    year: Optional[int] = None,
    genre: Optional[str] = None,
    min_rating: Optional[float] = None,
    limit: int = 20,
    offset: int = 0
) -> List[Dict[str, Any]]:
    """Search for movies with various filters."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        query = """
            SELECT DISTINCT m.id, m.title, m.year, m.overview, m.director,
                   m.avg_rating, m.rating_count
            FROM movies m
        """

        conditions = []
        params = []

        if genre:
            query += """
                JOIN movie_genres mg ON m.id = mg.movie_id
                JOIN genres g ON mg.genre_id = g.id
            """
            conditions.append("g.name = ?")
            params.append(genre)

        if title:
            conditions.append("m.title LIKE ?")
            params.append(f"%{title}%")

        if year:
            conditions.append("m.year = ?")
            params.append(year)

        if min_rating is not None:
            conditions.append("m.avg_rating >= ?")
            params.append(min_rating)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY m.avg_rating DESC, m.rating_count DESC"
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)

        movies = []
        for row in cursor.fetchall():
            movie = dict(row)
            movie_id = movie['id']

            # Get genres for each movie
            cursor.execute("""
                SELECT g.name
                FROM genres g
                JOIN movie_genres mg ON g.id = mg.genre_id
                WHERE mg.movie_id = ?
            """, (movie_id,))
            movie['genres'] = [g[0] for g in cursor.fetchall()]

            # Get cast for each movie
            cursor.execute("""
                SELECT c.id, c.name, mc.character_name, mc.cast_order
                FROM cast_members c
                JOIN movie_cast mc ON c.id = mc.cast_id
                WHERE mc.movie_id = ?
                ORDER BY mc.cast_order
                LIMIT 5
            """, (movie_id,))
            movie['cast'] = [
                {
                    'id': row[0],
                    'name': row[1],
                    'character_name': row[2],
                    'cast_order': row[3]
                }
                for row in cursor.fetchall()
            ]

            movies.append(movie)

        return movies


def get_movies_by_genre(genre: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get top-rated movies for a specific genre."""
    return search_movies(genre=genre, limit=limit)


def get_movies_by_year(year: int, limit: int = 10) -> List[Dict[str, Any]]:
    """Get movies from a specific year."""
    return search_movies(year=year, limit=limit)


@lru_cache(maxsize=DB_CACHE_SIZE)
def get_top_rated_movies(limit: int = 10, min_rating_count: int = 50) -> List[Dict[str, Any]]:
    """Get top-rated movies with minimum number of ratings.

    Cached: Results are cached in memory for faster repeated queries.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT m.id, m.title, m.year, m.overview, m.director,
                   m.avg_rating, m.rating_count
            FROM movies m
            WHERE m.rating_count >= ?
            ORDER BY m.avg_rating DESC, m.rating_count DESC
            LIMIT ?
        """, (min_rating_count, limit))

        movies = []
        for row in cursor.fetchall():
            movie = dict(row)
            movie_id = movie['id']

            cursor.execute("""
                SELECT g.name
                FROM genres g
                JOIN movie_genres mg ON g.id = mg.genre_id
                WHERE mg.movie_id = ?
            """, (movie_id,))
            movie['genres'] = [g[0] for g in cursor.fetchall()]

            cursor.execute("""
                SELECT c.id, c.name, mc.character_name, mc.cast_order
                FROM cast_members c
                JOIN movie_cast mc ON c.id = mc.cast_id
                WHERE mc.movie_id = ?
                ORDER BY mc.cast_order
                LIMIT 5
            """, (movie_id,))
            movie['cast'] = [
                {
                    'id': row[0],
                    'name': row[1],
                    'character_name': row[2],
                    'cast_order': row[3]
                }
                for row in cursor.fetchall()
            ]

            movies.append(movie)

        return movies


@lru_cache(maxsize=1)  # Only 1 entry needed - genres don't change
def get_all_genres() -> tuple:  # Changed to tuple (hashable) for caching
    """Get all available genres.

    Cached: Results are cached permanently (genres rarely change).
    Returns tuple instead of list for caching compatibility.
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM genres ORDER BY name")
        return tuple(row[0] for row in cursor.fetchall())


def get_database_stats() -> Dict[str, int]:
    """Get database statistics."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        stats = {}

        cursor.execute("SELECT COUNT(*) FROM movies")
        stats['movies_count'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM genres")
        stats['genres_count'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM ratings")
        stats['ratings_count'] = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT user_id) FROM ratings")
        stats['users_count'] = cursor.fetchone()[0]

        return stats


def search_movies_by_title(title: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Search movies by title (case-insensitive partial match)."""
    return search_movies(title=title, limit=limit)


def get_movie_recommendations(
    genre: Optional[str] = None,
    min_year: Optional[int] = None,
    max_year: Optional[int] = None,
    min_rating: float = 3.5,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Get movie recommendations based on criteria."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        query = """
            SELECT DISTINCT m.id, m.title, m.year, m.overview, m.director,
                   m.avg_rating, m.rating_count
            FROM movies m
        """

        conditions = ["m.rating_count >= 20"]
        params = []

        if genre:
            query += """
                JOIN movie_genres mg ON m.id = mg.movie_id
                JOIN genres g ON mg.genre_id = g.id
            """
            conditions.append("g.name = ?")
            params.append(genre)

        if min_rating is not None:
            conditions.append("m.avg_rating >= ?")
            params.append(min_rating)

        if min_year is not None:
            conditions.append("m.year >= ?")
            params.append(min_year)

        if max_year is not None:
            conditions.append("m.year <= ?")
            params.append(max_year)

        query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY m.avg_rating DESC, m.rating_count DESC"
        query += " LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)

        movies = []
        for row in cursor.fetchall():
            movie = dict(row)
            movie_id = movie['id']

            cursor.execute("""
                SELECT g.name
                FROM genres g
                JOIN movie_genres mg ON g.id = mg.genre_id
                WHERE mg.movie_id = ?
            """, (movie_id,))
            movie['genres'] = [g[0] for g in cursor.fetchall()]

            cursor.execute("""
                SELECT c.id, c.name, mc.character_name, mc.cast_order
                FROM cast_members c
                JOIN movie_cast mc ON c.id = mc.cast_id
                WHERE mc.movie_id = ?
                ORDER BY mc.cast_order
                LIMIT 5
            """, (movie_id,))
            movie['cast'] = [
                {
                    'id': row[0],
                    'name': row[1],
                    'character_name': row[2],
                    'cast_order': row[3]
                }
                for row in cursor.fetchall()
            ]

            movies.append(movie)

        return movies
