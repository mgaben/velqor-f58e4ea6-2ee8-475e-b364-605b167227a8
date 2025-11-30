# API Examples

## 🏥 Health Check

```bash
curl http://localhost:8000/api/health
```

---

## 📽️ Movies Endpoints

### 1. Get All Genres

```bash
curl http://localhost:8000/api/genres
```

### 2. List Movies (with various filters)

**Basic list (first 20 movies):**
```bash
curl http://localhost:8000/api/movies
```

**Search by title:**
```bash
curl "http://localhost:8000/api/movies?title=matrix"
curl "http://localhost:8000/api/movies?title=godfather"
```

**Filter by year:**
```bash
curl "http://localhost:8000/api/movies?year=1994"
curl "http://localhost:8000/api/movies?year=2010"
```

**Filter by genre:**
```bash
curl "http://localhost:8000/api/movies?genre=Action"
curl "http://localhost:8000/api/movies?genre=Comedy"
curl "http://localhost:8000/api/movies?genre=Sci-Fi"
```

**Filter by minimum rating:**
```bash
curl "http://localhost:8000/api/movies?min_rating=4.0"
curl "http://localhost:8000/api/movies?min_rating=4.5&limit=10"
```

**Combine filters (genre + year + rating):**
```bash
curl "http://localhost:8000/api/movies?genre=Action&year=1999&min_rating=4.0"
curl "http://localhost:8000/api/movies?genre=Drama&min_rating=4.5&limit=5"
```

**Pagination:**
```bash
curl "http://localhost:8000/api/movies?limit=10&offset=0"  # First page
curl "http://localhost:8000/api/movies?limit=10&offset=10" # Second page
```

### 3. Get Top-Rated Movies

```bash
curl "http://localhost:8000/api/movies/top-rated"
curl "http://localhost:8000/api/movies/top-rated?limit=20"
curl "http://localhost:8000/api/movies/top-rated?limit=5&min_rating_count=100"
```

### 4. Get Specific Movie by ID

```bash
curl http://localhost:8000/api/movies/1
curl http://localhost:8000/api/movies/858    # The Godfather
curl http://localhost:8000/api/movies/527    # Schindler's List
```

---

## 🤖 Query Endpoint (AI-Powered)

### Intent: Top-Rated Movies

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the best movies of all time?", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me the highest rated movies", "max_results": 10}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Top 5 movies", "max_results": 5}'
```

### Intent: Search by Genre

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me some good action movies", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "I want to watch a comedy", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the best sci-fi movies?", "max_results": 5}'
```

### Intent: Search by Year

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What movies came out in 1994?", "max_results": 10}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Best movies from the 90s", "max_results": 10}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me movies from 2010", "max_results": 5}'
```

### Intent: Search by Title

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about The Matrix", "max_results": 3}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Find Inception", "max_results": 3}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "I want to watch The Godfather", "max_results": 1}'
```

### Intent: Recommendations

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Recommend me some movies", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What should I watch tonight?", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Suggest some good thriller movies", "max_results": 5}'
```

### Intent: Genre + Year Combination

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Best action movies from 1999", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Show me drama films from the 1990s", "max_results": 10}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What are the top rated sci-fi movies from 2014?", "max_results": 5}'
```

### Intent: Off-Topic (should be rejected gracefully)

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the weather today?", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "How do I cook pasta?", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "asdfghjkl", "max_results": 5}'

curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "Tell me about quantum physics", "max_results": 5}'
```

---

## 📊 Pretty Print JSON (add jq)

```bash
curl http://localhost:8000/api/movies | jq .
curl http://localhost:8000/api/health | jq .
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "best movies", "max_results": 3}' | jq .
```
