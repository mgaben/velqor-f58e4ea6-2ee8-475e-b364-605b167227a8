import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database
DATABASE_PATH = BASE_DIR / "data" / "movies.db"

# Data paths
DATA_DIR = BASE_DIR / "data"
DATASET_DIR = DATA_DIR / "ml-latest-small"

# LLM Settings
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")  # openai or ollama
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

# Ollama settings
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama2")

# API Settings
API_TITLE = "Movie AI API"
API_VERSION = "1.0.0"
API_DESCRIPTION = """
A conversational AI API for answering questions about movies.

Features:
- Natural language query processing
- Structured movie data retrieval
- LLM-powered conversational responses
- Movie recommendations
"""

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT_JSON = os.getenv("LOG_FORMAT_JSON", "true").lower() == "true"
SERVICE_NAME = os.getenv("SERVICE_NAME", "movie_ai_api")

# Caching Configuration
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)
REDIS_URL = os.getenv("REDIS_URL", f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}")

# Semantic caching settings (optional - app works without Redis)
ENABLE_SEMANTIC_CACHE = (
    os.getenv("ENABLE_SEMANTIC_CACHE", "false").lower() == "true"
)  # Default: disabled
CACHE_TTL = int(
    os.getenv("CACHE_TTL", "3600")
)  # Cache time-to-live in seconds (1 hour default)
SEMANTIC_SIMILARITY_THRESHOLD = float(
    os.getenv("SEMANTIC_SIMILARITY_THRESHOLD", "0.90")
)  # 90% similarity

# MovieLens Dataset URLs
MOVIELENS_SMALL_URL = (
    "https://files.grouplens.org/datasets/movielens/ml-latest-small.zip"
)
MOVIELENS_DATASET_ZIP = DATA_DIR / "ml-latest-small.zip"
