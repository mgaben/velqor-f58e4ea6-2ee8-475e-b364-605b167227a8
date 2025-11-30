from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime


class GenreBase(BaseModel):
    name: str


class Genre(GenreBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class CastMember(BaseModel):
    id: int
    name: str
    character_name: Optional[str] = None
    cast_order: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class MovieBase(BaseModel):
    title: str
    year: Optional[int] = None
    overview: Optional[str] = None
    director: Optional[str] = None


class Movie(MovieBase):
    id: int
    avg_rating: float = 0.0
    rating_count: int = 0
    genres: List[str] = []
    cast: List[CastMember] = []
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MovieDetail(Movie):
    imdb_id: Optional[str] = None
    tmdb_id: Optional[int] = None


class MovieCreate(MovieBase):
    imdb_id: Optional[str] = None
    tmdb_id: Optional[int] = None
    genres: List[str] = []


class RatingBase(BaseModel):
    rating: float = Field(..., ge=0.5, le=5.0)


class Rating(RatingBase):
    id: int
    user_id: int
    movie_id: int
    timestamp: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class RatingCreate(RatingBase):
    user_id: int
    movie_id: int
    timestamp: Optional[int] = None


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500,
                      description="Natural language question about movies")
    max_results: Optional[int] = Field(default=10, ge=1, le=50,
                                       description="Maximum number of movies to retrieve")


class QueryResponse(BaseModel):
    query: str
    answer: str
    movies: List[Movie] = []
    intent: Optional[str] = None
    confidence: Optional[float] = None
    statistics: Optional[dict] = None


class MovieListParams(BaseModel):
    title: Optional[str] = None
    year: Optional[int] = None
    genre: Optional[str] = None
    min_rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    movies_count: int
    llm_available: bool
