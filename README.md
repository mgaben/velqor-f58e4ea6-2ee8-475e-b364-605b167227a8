# Movie AI API

A production-ready conversational AI API for movie recommendations and queries, powered by LangGraph workflows, semantic caching, and comprehensive observability.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.123+-green.svg)](https://fastapi.tiangolo.com/)
[![LangChain](https://img.shields.io/badge/LangChain-latest-orange.svg)](https://python.langchain.com/)
[![Docker](https://img.shields.io/badge/Docker-ready-blue.svg)](https://www.docker.com/)

## 📋 Table of Contents

- [Features](#-features)
- [Quick Start](#-quick-start)
- [Architecture](#-architecture)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Docker Deployment](#-docker-deployment)
- [Kubernetes/Helm](#-kuberneteshelm-deployment)
- [API Documentation](#-api-documentation)
- [Advanced Features](#-advanced-features)
- [Testing](#-testing)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)

## ✨ Features

### Core Capabilities
- **🤖 LangGraph-Powered Workflows** - Stateful multi-step query processing with intent detection, entity extraction, and response generation
- **🗄️ SQLite Database** - Pre-loaded with MovieLens dataset (62,000+ movies with ratings and genres)
- **🔄 Multi-Tier Caching** - LRU database caching + semantic caching with Redis
- **🌐 Multi-Provider LLM Support** - Works with OpenAI, Ollama, and other LangChain-compatible providers
- **📊 Comprehensive Logging** - Structured JSON logging with Fluent Bit and OpenSearch integration
- **🐳 Production-Ready** - Docker, Docker Compose, and Helm chart support
- **✅ Well Tested** - 65+ passing tests with 80%+ coverage

### Intelligence Features
- **Intent Detection** - Automatically understands user queries (search, recommendation, top-rated, etc.)
- **Entity Extraction** - Extracts genres, years, titles, and rating preferences from natural language
- **Semantic Caching** - Returns cached responses for semantically similar queries
- **Context-Aware Responses** - Generates natural, conversational answers based on actual movie data

### Operations Features
- **Health Monitoring** - `/api/health` endpoint with database and LLM connectivity checks
- **Graceful Degradation** - Works without Redis or LLM if needed
- **Horizontal Scaling** - Stateless design ready for Kubernetes deployment
- **Observability** - Structured logging, cache statistics, and LLM token tracking

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- SQLite (included with Python)
- (Optional) Redis for semantic caching
- (Optional) Docker and Docker Compose

### 1. Clone and Install

```bash
# Clone the repository
git clone https://github.com/mgaben/velqor-f58e4ea6-2ee8-475e-b364-605b167227a8.git
cd velqor-f58e4ea6-2ee8-475e-b364-605b167227a8

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Set Up Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
# Minimum required:
LLM_PROVIDER=ollama  # or openai
OLLAMA_BASE_URL=http://localhost:11434  # default if using Ollama
OLLAMA_MODEL=gemma3:1b  # a fair small model as an example
OPENAI_API_KEY=your-key-here  # if using OpenAI
```

### 3. Load Movie Data

```bash
# Download and import MovieLens dataset
python setup_data.py
```

### 4. Run the API

```bash
# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 5. Test It Out

Open interactive API docs at http://localhost:8000/docs

# Or test via curl
``` bash
curl -X POST "http://localhost:8000/api/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the best sci-fi movies from the 1990s?", "max_results": 5}'
```

## Architecture

### System Overview

```
┌─────────────┐
│   Client    │
│  (Browser)  │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────────┐
│         FastAPI Application             │
│  ┌─────────────────────────────────┐    │
│  │    Query Endpoint (/api/query)  │    │
│  └───────────┬─────────────────────┘    │
│              │                          │
│              ▼                         │
│  ┌─────────────────────────────────┐   │
│  │   LangGraph Workflow Engine     │   │
│  │  ┌──────────────────────────┐   │   │
│  │  │ 1. detect_intent_node    │   │   │
│  │  │    (with semantic cache) │   │   │
│  │  └──────────┬───────────────┘   │   │
│  │             ▼                   │   │
│  │  ┌──────────────────────────┐   │   │
│  │  │ 2. analyze_query_node    │   │   │
│  │  │    (entity extraction)   │   │   │
│  │  └──────────┬───────────────┘   │   │
│  │             ▼                   │   │
│  │  ┌──────────────────────────┐   │   │
│  │  │ 3. retrieve_movies_node  │   │   │
│  │  │    (database queries)    │   │   │
│  │  └──────────┬───────────────┘   │   │
│  │             ▼                   │   │
│  │  ┌──────────────────────────┐   │   │
│  │  │ 4. format_context_node   │   │   │
│  │  └──────────┬───────────────┘   │   │
│  │             ▼                   │   │
│  │  ┌──────────────────────────┐   │   │
│  │  │ 5. generate_response     │   │   │
│  │  │    (conversational AI)   │   │   │
│  │  └──────────────────────────┘   │   │
│  └─────────────────────────────────┘   │
└─────────────────────────────────────────┘
       │                    │
       ▼                    ▼
┌─────────────┐    ┌─────────────────┐
│   SQLite    │    │  Redis Cache    │
│  (Movies)   │    │  (Semantic)     │
└─────────────┘    └─────────────────┘
```

### Tech Stack

- **Framework**: FastAPI 0.104+
- **LLM Orchestration**: LangGraph + LangChain
- **Database**: SQLite with MovieLens dataset
- **Caching**: Redis (semantic) + LRU (in-memory)
- **Logging**: Python logging + Fluent Bit + OpenSearch
- **Deployment**: Docker, Docker Compose, Kubernetes (Helm)
- **Testing**: Pytest with 65+ tests

## 📦 Installation

### Development Setup

```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies (optional)
pip install pytest pytest-cov pytest-asyncio httpx

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration
# .env.testsetup is my settings used during testing

# 5. Download and load movie data
python setup_data.py

# 6. Run tests to verify setup
pytest tests/ -v

# 7. Start the server
uvicorn app.main:app --reload
```

### Quick Start with Docker Compose

```bash
# Start all services (API + Redis + OpenSearch + Fluent Bit)
docker-compose up -d

# View logs
docker-compose logs -f movie-api

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### Docker Compose Services

The `docker-compose.yml` includes:

1. **movie-api** - Main FastAPI application
2. **redis** - Semantic cache backend
3. **opensearch** - Log storage and search
4. **opensearch-dashboards** - Log visualization
5. **fluent-bit** - Log collection and forwarding

### Accessing Services

- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **OpenSearch Dashboards**: http://localhost:5601
- **Redis**: localhost:6379

### Environment Variables for Docker

Use `.env` or set variables in `docker-compose.yml`. Note that if Ollama is used, it should be run on local machine, it is not dockerized. Therefore the base URL for Ollama should be set to the following:

```yaml
environment:
  - LLM_PROVIDER=ollama
  - OLLAMA_BASE_URL=http://host.docker.internal:11434
  - ENABLE_SEMANTIC_CACHE=true
  - REDIS_URL=redis://redis:6379/0
```

```bash
# Use Docker Compose (recommended)
docker-compose up -d
docker-compose logs -f movie-api
# Or use the production startup command
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file with the following configuration:

```bash
# === LLM Configuration ===
LLM_PROVIDER=ollama              # Options: openai, ollama
OPENAI_API_KEY=sk-...            # Required if using OpenAI
OPENAI_MODEL=gpt-3.5-turbo       # OpenAI model name
OLLAMA_BASE_URL=http://localhost:11434  # Ollama server URL
OLLAMA_MODEL=llama2              # Ollama model name

# === Database Configuration ===
DATABASE_URL=data/movies.db      # Path to SQLite database

# === Caching Configuration ===
ENABLE_SEMANTIC_CACHE=true       # Enable Redis semantic caching
REDIS_HOST=localhost             # Redis server host
REDIS_PORT=6379                  # Redis server port
REDIS_DB=0                       # Redis database number
REDIS_URL=redis://localhost:6379/0  # Full Redis URL (alternative)
CACHE_TTL=3600                   # Cache TTL in seconds (1 hour)
SEMANTIC_SIMILARITY_THRESHOLD=0.99  # Similarity threshold (0.80-0.99)

# === API Configuration ===
API_TITLE=Movie-AI-API
API_VERSION=1.0.0
API_PREFIX=/api
CORS_ORIGINS=*                   # CORS allowed origins (comma-separated)

# === Logging Configuration ===
LOG_LEVEL=INFO                   # DEBUG, INFO, WARNING, ERROR
SERVICE_NAME=movie_ai_api        # Service name for logs
LOG_FORMAT=json                  # json or text

# === LangGraph Configuration ===
USE_LANGGRAPH=true               # Enable LangGraph workflow
MAX_QUERY_LENGTH=500             # Maximum query length
DEFAULT_MAX_RESULTS=10           # Default number of movies to return
```

### Cache Strategy Configuration

The semantic cache is **selectively enabled** for optimal performance:

- **Intent Detection**: ✅ Uses semantic cache (most beneficial)
- **Entity Extraction**: ❌ No cache (needs fresh analysis)
- **Response Generation**: ❌ No cache (needs fresh responses)

This strategy prevents cache collisions while maintaining performance benefits.

## ☸️ Kubernetes/Helm Deployment

### Prerequisites

- Kubernetes cluster (1.20+)
- Helm 3.0+
- kubectl configured

### Install with Helm

```bash
# Navigate to Helm chart directory
cd helm-chart/movie-ai

# Install with default values
helm install movie-ai . --namespace movie-ai --create-namespace

# Or with custom values
helm install movie-ai . \
  --namespace movie-ai \
  --create-namespace \
  --values values-dev.yaml \
  --set api.env.OPENAI_API_KEY=sk-your-key-here
```

### Available Value Files

- `values.yaml` - Default configuration
- `values-dev.yaml` - Development (minimal resources, debug logging)

### Upgrade Deployment

```bash
# Upgrade with new values
helm upgrade movie-ai . \
  --namespace movie-ai \
  --values values-production.yaml

# Rollback if needed
helm rollback movie-ai --namespace movie-ai
```

### Uninstall

```bash
helm uninstall movie-ai --namespace movie-ai
```

See [helm-chart/movie-ai/README.md](./helm-chart/movie-ai/README.md) for detailed Kubernetes documentation.

## 📚 API Documentation

### Interactive Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

See [API_EXAMPLES.md](./API_EXAMPLES.md) for examples.

## 🎯 Advanced Features

### Semantic Caching

The semantic cache uses OpenAI embeddings to match similar queries:

```python
# First query
"What are the best sci-fi movies?" → LLM call (2000ms)

# Similar query (cache hit!)
"Show me top science fiction films" → Cached (15ms)
# 133x faster, $0 cost
```

**Configuration**:
```bash
ENABLE_SEMANTIC_CACHE=true
SEMANTIC_SIMILARITY_THRESHOLD=0.99  # Higher = more strict
```

### LangGraph Workflow

Multi-step stateful processing:

1. **Intent Detection** (with semantic cache)
2. **Entity Extraction**
3. **Movie Retrieval**
4. **Context Formatting**
5. **Response Generation**

### Logging and Observability

Structured JSON logging with OpenSearch integration:

```json
{
  "timestamp": "2025-11-30T10:30:45",
  "level": "INFO",
  "logger": "app.api.query",
  "message": "Received query: best action movies",
  "service": "movie_ai_api"
}
```

**View logs in OpenSearch Dashboards**:
1. Navigate to http://localhost:5601
2. Create index pattern: `movie-ai-*`
3. View logs in Discover tab

### Multi-Provider LLM Support

Switch between providers easily:

**OpenAI**:
```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-3.5-turbo
```

**Ollama** (local):
```bash
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama2
```

## 🧪 Testing

### Run All Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test file
pytest tests/test_api.py -v

# Run specific test
pytest tests/test_api.py::test_health_endpoint -v
```

### Test Categories

```bash
# Run only unit tests (fast)
pytest tests/ -m unit

# Run only integration tests
pytest tests/ -m integration

# Skip tests requiring database
pytest tests/ -m "not requires_db"

# Skip tests requiring LLM
pytest tests/ -m "not requires_llm"
```

### Test Coverage

Current coverage: **65 tests passing, 80%+ code coverage**

```
tests/
├── test_api.py                    # API endpoint tests
├── test_api_integration.py        # Integration tests
├── test_cache.py                  # Cache utility tests
├── test_database_queries.py       # Database query tests (mocked)
├── test_database_queries_simple.py # Database tests (real DB)
├── test_langgraph_service.py      # LangGraph workflow tests
├── test_queries.py                # Query processing tests
└── conftest.py                    # Pytest fixtures
```

See [tests/README.md](./tests/README.md) for detailed testing documentation.

## 🔧 Troubleshooting

### Common Issues

#### 1. LLM Connection Issues

**Problem**: `Error: Could not connect to Ollama`

**Solution**:
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# Start Ollama
ollama serve

# Pull model if needed
ollama pull llama2
```

#### 2. Redis Connection Failed

**Problem**: `[Cache] Redis connection failed`

**Solution**:
```bash
# Check if Redis is running
redis-cli ping  # Should return PONG

# Start Redis
redis-server

# Or in Docker
docker run -d -p 6379:6379 redis:latest
```

#### 3. No Movies in Database

**Problem**: API returns empty results

**Solution**:
```bash
# Reload the dataset
python setup_data.py

# Verify database
sqlite3 data/movies.db "SELECT COUNT(*) FROM movies;"
```

### Debug Mode

Enable debug logging:

```bash
# In .env
LOG_LEVEL=DEBUG

# Or export environment variable
export LOG_LEVEL=DEBUG
uvicorn app.main:app --reload
```
