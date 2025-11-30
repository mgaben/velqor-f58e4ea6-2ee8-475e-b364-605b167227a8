#!/usr/bin/env python3
"""
Data ingestion script for MovieLens dataset.
Downloads and loads the MovieLens small dataset into the SQLite database.
"""

import sys
import csv
import re
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from app.models.database import get_db_connection, init_database
from app.utils.logger import setup_logger
from config.settings import (
    DATA_DIR, DATASET_DIR, MOVIELENS_SMALL_URL,
    MOVIELENS_DATASET_ZIP
)

logger = setup_logger(__name__)


def download_dataset():
    """Download the MovieLens dataset if not already present."""
    import urllib.request

    if MOVIELENS_DATASET_ZIP.exists():
        logger.info(f"Dataset already downloaded at {MOVIELENS_DATASET_ZIP}")
        return

    logger.info(f"Downloading MovieLens dataset from {MOVIELENS_SMALL_URL}...")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        urllib.request.urlretrieve(MOVIELENS_SMALL_URL, MOVIELENS_DATASET_ZIP)
        logger.info("Download completed successfully")
    except Exception as e:
        logger.error(f"Failed to download dataset: {e}")
        raise


def extract_dataset():
    """Extract the downloaded dataset."""
    if DATASET_DIR.exists():
        logger.info(f"Dataset already extracted at {DATASET_DIR}")
        return

    logger.info("Extracting dataset...")
    try:
        with zipfile.ZipFile(MOVIELENS_DATASET_ZIP, 'r') as zip_ref:
            zip_ref.extractall(DATA_DIR)
        logger.info("Extraction completed successfully")
    except Exception as e:
        logger.error(f"Failed to extract dataset: {e}")
        raise


def parse_movie_title(title: str) -> Tuple[str, int]:
    """
    Parse movie title to extract title and year.
    Example: "Toy Story (1995)" -> ("Toy Story", 1995)
    """
    match = re.match(r'^(.+?)\s*\((\d{4})\)$', title.strip())
    if match:
        return match.group(1).strip(), int(match.group(2))
    return title.strip(), None


def load_genres(conn) -> Dict[str, int]:
    """Load all unique genres into the database and return a mapping."""
    logger.info("Loading genres...")
    cursor = conn.cursor()

    movies_file = DATASET_DIR / "movies.csv"
    all_genres = set()

    with open(movies_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            genres = row['genres'].split('|')
            all_genres.update(g for g in genres if g and g != '(no genres listed)')

    genre_map = {}
    for genre in sorted(all_genres):
        cursor.execute("INSERT OR IGNORE INTO genres (name) VALUES (?)", (genre,))
        cursor.execute("SELECT id FROM genres WHERE name = ?", (genre,))
        genre_map[genre] = cursor.fetchone()[0]

    logger.info(f"Loaded {len(genre_map)} genres")
    return genre_map


def load_movies(conn, genre_map: Dict[str, int]):
    """Load movies from the CSV file into the database."""
    logger.info("Loading movies...")
    cursor = conn.cursor()

    movies_file = DATASET_DIR / "movies.csv"
    movie_count = 0

    with open(movies_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = int(row['movieId'])
            title_with_year = row['title']
            title, year = parse_movie_title(title_with_year)
            genres = row['genres'].split('|')

            # Insert movie
            cursor.execute("""
                INSERT OR REPLACE INTO movies (id, title, year)
                VALUES (?, ?, ?)
            """, (movie_id, title, year))

            # Insert movie-genre relationships
            for genre in genres:
                if genre and genre != '(no genres listed)' and genre in genre_map:
                    cursor.execute("""
                        INSERT OR IGNORE INTO movie_genres (movie_id, genre_id)
                        VALUES (?, ?)
                    """, (movie_id, genre_map[genre]))

            movie_count += 1
            if movie_count % 1000 == 0:
                logger.info(f"Loaded {movie_count} movies...")

    logger.info(f"Loaded {movie_count} movies total")


def load_ratings(conn):
    """Load ratings from the CSV file into the database."""
    logger.info("Loading ratings...")
    cursor = conn.cursor()

    ratings_file = DATASET_DIR / "ratings.csv"
    rating_count = 0
    batch_size = 5000
    batch = []

    with open(ratings_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            batch.append((
                int(row['userId']),
                int(row['movieId']),
                float(row['rating']),
                int(row['timestamp'])
            ))

            if len(batch) >= batch_size:
                cursor.executemany("""
                    INSERT INTO ratings (user_id, movie_id, rating, timestamp)
                    VALUES (?, ?, ?, ?)
                """, batch)
                rating_count += len(batch)
                batch = []
                logger.info(f"Loaded {rating_count} ratings...")

        # Insert remaining ratings
        if batch:
            cursor.executemany("""
                INSERT INTO ratings (user_id, movie_id, rating, timestamp)
                VALUES (?, ?, ?, ?)
            """, batch)
            rating_count += len(batch)

    logger.info(f"Loaded {rating_count} ratings total")


def update_movie_statistics(conn):
    """Update average ratings and rating counts for all movies."""
    logger.info("Calculating movie statistics...")
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE movies
        SET avg_rating = (
            SELECT AVG(rating)
            FROM ratings
            WHERE ratings.movie_id = movies.id
        ),
        rating_count = (
            SELECT COUNT(*)
            FROM ratings
            WHERE ratings.movie_id = movies.id
        )
        WHERE id IN (SELECT DISTINCT movie_id FROM ratings)
    """)

    logger.info("Movie statistics updated successfully")


def load_links(conn):
    """Load IMDb and TMDb IDs from links.csv if available."""
    logger.info("Loading movie links (IMDb/TMDb IDs)...")
    cursor = conn.cursor()

    links_file = DATASET_DIR / "links.csv"
    if not links_file.exists():
        logger.warning("links.csv not found, skipping...")
        return

    link_count = 0
    with open(links_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            movie_id = int(row['movieId'])
            imdb_id = f"tt{row['imdbId']}" if row['imdbId'] else None
            tmdb_id = int(row['tmdbId']) if row['tmdbId'] else None

            cursor.execute("""
                UPDATE movies
                SET imdb_id = ?, tmdb_id = ?
                WHERE id = ?
            """, (imdb_id, tmdb_id, movie_id))

            link_count += 1

    logger.info(f"Updated {link_count} movie links")


def main():
    """Main function to orchestrate data loading."""
    logger.info("Starting data ingestion process...")

    # Download and extract dataset
    download_dataset()
    extract_dataset()

    # Initialize database
    logger.info("Initializing database...")
    init_database()

    # Load data
    with get_db_connection() as conn:
        genre_map = load_genres(conn)
        load_movies(conn, genre_map)
        load_ratings(conn)
        load_links(conn)
        update_movie_statistics(conn)

    logger.info("Data ingestion completed successfully!")

    # Print summary
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM movies")
        movie_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM genres")
        genre_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM ratings")
        rating_count = cursor.fetchone()[0]

        logger.info(f"""
Database Summary:
- Movies: {movie_count}
- Genres: {genre_count}
- Ratings: {rating_count}
        """)


if __name__ == "__main__":
    main()
