import sqlite3
from typing import Optional
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)

DATABASE_PATH = "data/movies.db"


@contextmanager
def get_db_connection():
    """Context manager for database connections."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()


def init_database():
    """Initialize the database with required tables."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        # Movies table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                year INTEGER,
                overview TEXT,
                director TEXT,
                imdb_id TEXT,
                tmdb_id INTEGER,
                avg_rating REAL DEFAULT 0.0,
                rating_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Genres table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS genres (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)

        # Movie-Genre relationship table (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movie_genres (
                movie_id INTEGER,
                genre_id INTEGER,
                PRIMARY KEY (movie_id, genre_id),
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
                FOREIGN KEY (genre_id) REFERENCES genres(id) ON DELETE CASCADE
            )
        """)

        # Cast members table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cast_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        """)

        # Movie-Cast relationship table (many-to-many)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movie_cast (
                movie_id INTEGER,
                cast_id INTEGER,
                character_name TEXT,
                cast_order INTEGER,
                PRIMARY KEY (movie_id, cast_id),
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE,
                FOREIGN KEY (cast_id) REFERENCES cast_members(id) ON DELETE CASCADE
            )
        """)

        # Ratings table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                movie_id INTEGER NOT NULL,
                rating REAL NOT NULL CHECK(rating >= 0.5 AND rating <= 5.0),
                timestamp INTEGER,
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE
            )
        """)

        # Create indexes for better query performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movies_title
            ON movies(title)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movies_year
            ON movies(year)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_ratings_movie
            ON ratings(movie_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movie_genres_movie
            ON movie_genres(movie_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movie_genres_genre
            ON movie_genres(genre_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movie_cast_movie
            ON movie_cast(movie_id)
        """)

        conn.commit()
        logger.info("Database initialized successfully")


def drop_all_tables():
    """Drop all tables - useful for testing or resetting the database."""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("DROP TABLE IF EXISTS ratings")
        cursor.execute("DROP TABLE IF EXISTS movie_cast")
        cursor.execute("DROP TABLE IF EXISTS cast_members")
        cursor.execute("DROP TABLE IF EXISTS movie_genres")
        cursor.execute("DROP TABLE IF EXISTS genres")
        cursor.execute("DROP TABLE IF EXISTS movies")

        conn.commit()
        logger.info("All tables dropped successfully")
