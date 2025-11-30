from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models.schemas import Movie, MovieDetail
from app.utils.queries import (
    get_movie_by_id,
    search_movies,
    get_top_rated_movies,
    get_all_genres
)
from app.utils.logger import setup_logger

logger = setup_logger(__name__)
router = APIRouter()


@router.get("/movies", response_model=List[Movie])
async def list_movies(
    title: Optional[str] = Query(None, description="Filter by movie title (partial match)"),
    year: Optional[int] = Query(None, description="Filter by release year"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    min_rating: Optional[float] = Query(None, ge=0.0, le=5.0, description="Minimum average rating"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip")
):
    """
    List movies with optional filters.

    - **title**: Search by movie title (case-insensitive partial match)
    - **year**: Filter by release year
    - **genre**: Filter by genre
    - **min_rating**: Minimum average rating (0.0 to 5.0)
    - **limit**: Maximum number of results (default: 20, max: 100)
    - **offset**: Number of results to skip for pagination
    """
    try:
        movies = search_movies(
            title=title,
            year=year,
            genre=genre,
            min_rating=min_rating,
            limit=limit,
            offset=offset
        )
        return movies
    except Exception as e:
        logger.error(f"Error listing movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/movies/top-rated", response_model=List[Movie])
async def get_top_movies(
    limit: int = Query(10, ge=1, le=50, description="Number of movies to return"),
    min_rating_count: int = Query(50, ge=1, description="Minimum number of ratings required")
):
    """
    Get top-rated movies.

    - **limit**: Number of movies to return (default: 10, max: 50)
    - **min_rating_count**: Minimum number of ratings required (default: 50)
    """
    try:
        movies = get_top_rated_movies(limit=limit, min_rating_count=min_rating_count)
        return movies
    except Exception as e:
        logger.error(f"Error getting top-rated movies: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/movies/{movie_id}", response_model=MovieDetail)
async def get_movie(movie_id: int):
    """
    Get detailed information about a specific movie by ID.

    - **movie_id**: The unique identifier of the movie
    """
    try:
        movie = get_movie_by_id(movie_id)
        if not movie:
            raise HTTPException(status_code=404, detail=f"Movie with ID {movie_id} not found")
        return movie
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting movie {movie_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/genres", response_model=List[str])
async def list_genres():
    """
    Get a list of all available movie genres.
    """
    try:
        genres = get_all_genres()
        return genres
    except Exception as e:
        logger.error(f"Error listing genres: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
