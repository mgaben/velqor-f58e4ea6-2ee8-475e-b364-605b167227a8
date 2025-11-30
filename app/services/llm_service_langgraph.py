"""
LangGraph-based LLM service for movie query processing.

This module uses LangGraph to create a stateful, multi-step workflow for
processing movie queries and generating intelligent responses.

Supports both OpenAI and Ollama LLM providers.
"""

import re
import time
from typing import Dict, List, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, StateGraph

from app.utils.cache import setup_semantic_cache
from app.utils.logger import setup_logger
from app.utils.queries import (
    get_movie_recommendations,
    get_movies_by_genre,
    get_movies_by_year,
    get_top_rated_movies,
    search_movies,
    search_movies_by_title,
)
from config.settings import (
    LLM_PROVIDER,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)

logger = setup_logger(__name__)

# Note: Semantic caching is now selectively enabled only for intent detection
# to avoid cache collisions between different types of LLM calls


def is_llm_available() -> bool:
    """Check if LLM service is available."""
    if LLM_PROVIDER == "openai":
        return bool(OPENAI_API_KEY)
    elif LLM_PROVIDER == "ollama":
        try:
            import requests

            response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
            return response.status_code == 200
        except Exception:
            return False
    return False


# Define the state structure for our graph
class MovieQueryState(TypedDict):
    """State that gets passed between nodes in the graph."""

    query: str
    movies_data: List[Dict]
    intent: str
    confidence: float
    analysis: str
    response: str
    metadata: Dict
    max_results: int  # Maximum number of movies to return
    # Extracted entities
    extracted_entities: Dict  # Will contain: genre, year, title, min_rating, etc.
    # Statistics tracking
    statistics: Dict  # Token usage and runtime stats


def create_llm(use_cache=False):
    """
    Create and configure the LLM instance based on provider.

    Args:
        use_cache: If True, enables semantic caching for this LLM instance.
                   Only used for intent detection to avoid cache collisions.
    """
    try:
        # Setup semantic cache if requested
        if use_cache:
            cache_instance = setup_semantic_cache()
            if cache_instance:
                from langchain_core.globals import set_llm_cache

                set_llm_cache(cache_instance)
                logger.info("[LangGraph] Semantic caching enabled for this LLM call")

        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            from langchain_openai import ChatOpenAI

            return ChatOpenAI(
                model=OPENAI_MODEL, temperature=0.7, openai_api_key=OPENAI_API_KEY
            )
        elif LLM_PROVIDER == "ollama":
            from langchain_ollama import OllamaLLM

            return OllamaLLM(
                base_url=OLLAMA_BASE_URL, model=OLLAMA_MODEL, temperature=0.7
            )
        else:
            logger.warning(f"[LangGraph] Unsupported LLM provider: {LLM_PROVIDER}")
            return None
    except Exception as e:
        logger.error(f"[LangGraph] Error creating LLM: {e}")
        return None


def initialize_statistics(state: MovieQueryState) -> None:
    """Initialize statistics tracking in state."""
    if "statistics" not in state or state["statistics"] is None:
        state["statistics"] = {
            "components": {},
            "total_tokens": {"input": 0, "output": 0, "total": 0},
            "total_runtime_ms": 0,
        }


def track_llm_call(
    state: MovieQueryState,
    component: str,
    input_tokens: int,
    output_tokens: int,
    runtime_ms: float,
) -> None:
    """Track token usage and runtime for an LLM call."""
    initialize_statistics(state)

    stats = state["statistics"]
    stats["components"][component] = {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "runtime_ms": round(runtime_ms, 2),
    }

    # Update totals
    stats["total_tokens"]["input"] += input_tokens
    stats["total_tokens"]["output"] += output_tokens
    stats["total_tokens"]["total"] += input_tokens + output_tokens
    stats["total_runtime_ms"] += runtime_ms


def estimate_tokens(text: str) -> int:
    """
    Estimate token count for text (rough approximation).
    Used for Ollama which doesn't return token counts.
    Rule of thumb: ~4 characters per token for English.
    """
    return len(text) // 4


def detect_intent_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 1: Detect the user's intent using LLM.
    Much smarter than regex-based detection.
    Uses semantic caching to speed up repeated similar queries.
    """
    logger.info(f"[LangGraph] Detecting intent: {state['query']}")

    # Use semantic caching for intent detection (safe and beneficial)
    llm = create_llm(use_cache=True)
    if not llm:
        state["intent"] = "general"
        state["confidence"] = 0.5
        logger.warning("[LangGraph] No LLM available, using default intent")
        return state

    try:
        intent_prompt = f"""[INTENT_CLASSIFICATION_TASK]
You are an expert at understanding user intent for movie-related queries.

Analyze this question and identify the PRIMARY intent. Choose ONE from:
- "search_by_title": User wants to find a specific movie by name
- "search_by_genre": User wants movies of a specific genre
- "search_by_year": User wants movies from a specific year or time period
- "movie_info": User wants information about a specific movie
- "recommendation": User wants movie recommendations
- "top_rated": User wants the best/highest rated movies
- "comparison": User wants to compare movies
- "general": General movie question or unclear intent
- "off_topic": Query is nonsensical, gibberish, random characters, or completely unrelated to movies (e.g., weather, cooking, math)

Also provide a confidence score (0.0 to 1.0).

User Question: {state["query"]}

Respond in this exact format:
Intent: [intent_name]
Confidence: [0.0-1.0]
Reasoning: [brief explanation]"""

        # Track LLM call timing and tokens
        start_time = time.time()

        if LLM_PROVIDER == "openai":
            prompt = ChatPromptTemplate.from_messages(
                [
                    SystemMessage(content="You are a movie query intent classifier."),
                    HumanMessage(content=intent_prompt),
                ]
            )
            chain = prompt | llm
            result = chain.invoke({})
            response_text = result.content

            # Extract token usage from OpenAI response (handle different LangChain versions)
            try:
                # Try newer version (usage_metadata)
                if hasattr(result, "usage_metadata") and result.usage_metadata:
                    input_tokens = result.usage_metadata.get("input_tokens", 0)
                    output_tokens = result.usage_metadata.get("output_tokens", 0)
                # Try older version (response_metadata)
                elif hasattr(result, "response_metadata") and result.response_metadata:
                    input_tokens = result.response_metadata.get("token_usage", {}).get(
                        "prompt_tokens", 0
                    )
                    output_tokens = result.response_metadata.get("token_usage", {}).get(
                        "completion_tokens", 0
                    )
                else:
                    # Fallback to estimation
                    input_tokens = estimate_tokens(intent_prompt)
                    output_tokens = estimate_tokens(response_text)
            except Exception:
                # Fallback to estimation on any error
                input_tokens = estimate_tokens(intent_prompt)
                output_tokens = estimate_tokens(response_text)
        else:
            # Ollama
            response_text = llm.invoke(intent_prompt)

            # Estimate tokens for Ollama (doesn't provide token counts)
            input_tokens = estimate_tokens(intent_prompt)
            output_tokens = estimate_tokens(response_text)

        runtime_ms = (time.time() - start_time) * 1000
        track_llm_call(state, "detect_intent", input_tokens, output_tokens, runtime_ms)

        # Clear semantic cache after intent detection to prevent cache collisions with other steps
        from langchain_core.globals import set_llm_cache

        set_llm_cache(None)
        logger.info("[LangGraph] Semantic cache disabled after intent detection")

        # Parse the response
        lines = response_text.strip().split("\n")
        intent = "general"
        confidence = 0.5
        reasoning = ""

        for line in lines:
            if line.startswith("Intent:"):
                intent = line.split(":", 1)[1].strip().lower()
            elif line.startswith("Confidence:"):
                try:
                    confidence = float(line.split(":", 1)[1].strip())
                except ValueError:
                    confidence = 0.7
            elif line.startswith("Reasoning:"):
                reasoning = line.split(":", 1)[1].strip()

        state["intent"] = intent
        state["confidence"] = confidence
        state["metadata"]["intent_reasoning"] = reasoning

        logger.info(
            f"[LangGraph] Intent detected: {intent} (confidence: {confidence:.2f})"
        )
        logger.info(f"[LangGraph] Reasoning: {reasoning}")

    except Exception as e:
        logger.error(f"[LangGraph] Error in intent detection: {e}")
        # Re-raise - let it fail properly
        raise

    return state


def analyze_query_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 2: Extract entities and analyze query details.
    Focuses on entity extraction now that intent is already detected.
    """
    logger.info(f"[LangGraph] Analyzing query entities: {state['query']}")

    llm = create_llm()
    if not llm:
        state["analysis"] = "No LLM available for entity extraction"
        state["extracted_entities"] = {}
        return state

    try:
        analysis_prompt = f"""[ENTITY_EXTRACTION_TASK]
You are a movie query entity extractor.

The user's intent has been identified as: {state["intent"]}

Extract all relevant entities from this query:
- Movie titles (if mentioned)
- Genres (Action, Comedy, Drama, Sci-Fi, Horror, Romance, Thriller, etc.)
- Years or time periods:
  * Look for: "in 1980", "from 2020", "1990s", "during the 90s", etc.
  * Extract the 4-digit year or decade
  * Examples: "in 1980" → 1980, "from the 90s" → 1995 (mid-90s)
- Rating requirements - USE THESE GUIDELINES:
  * "best" / "greatest" / "top" → 4.0
  * "highly rated" / "good" → 3.5
  * "decent" / "watchable" → 3.0
  * Specific number (e.g., "above 4.5") → use that number
  * No quality mentioned → "none"

User Question: {state["query"]}

Respond in this EXACT format:
Genre: [genre name or "none"]
Year: [year/period or "none"]
Title: [movie title or "none"]
MinRating: [number 0-5 or "none"]
Description: [brief summary]"""

        # Track LLM call timing and tokens
        start_time = time.time()

        if LLM_PROVIDER == "openai":
            prompt = ChatPromptTemplate.from_messages(
                [
                    SystemMessage(content="You are a movie entity extractor."),
                    HumanMessage(content=analysis_prompt),
                ]
            )
            chain = prompt | llm
            result = chain.invoke({})
            response_text = result.content

            # Extract token usage from OpenAI response (handle different LangChain versions)
            try:
                if hasattr(result, "usage_metadata") and result.usage_metadata:
                    input_tokens = result.usage_metadata.get("input_tokens", 0)
                    output_tokens = result.usage_metadata.get("output_tokens", 0)
                elif hasattr(result, "response_metadata") and result.response_metadata:
                    input_tokens = result.response_metadata.get("token_usage", {}).get(
                        "prompt_tokens", 0
                    )
                    output_tokens = result.response_metadata.get("token_usage", {}).get(
                        "completion_tokens", 0
                    )
                else:
                    input_tokens = estimate_tokens(analysis_prompt)
                    output_tokens = estimate_tokens(response_text)
            except Exception:
                input_tokens = estimate_tokens(analysis_prompt)
                output_tokens = estimate_tokens(response_text)
        else:
            # Ollama
            response_text = llm.invoke(analysis_prompt)

            # Estimate tokens for Ollama
            input_tokens = estimate_tokens(analysis_prompt)
            output_tokens = estimate_tokens(response_text)

        runtime_ms = (time.time() - start_time) * 1000
        track_llm_call(state, "analyze_query", input_tokens, output_tokens, runtime_ms)

        # Parse the structured response
        logger.info(f"[LangGraph] LLM entity extraction response:\n{response_text}")
        entities = {}
        lines = response_text.strip().split("\n")

        for line in lines:
            if line.startswith("Genre:"):
                genre = line.split(":", 1)[1].strip()
                # Handle both "none" and "[none]"
                genre_clean = genre.strip("[]").lower()
                entities["genre"] = (
                    None if genre_clean == "none" or genre == "" else genre
                )
            elif line.startswith("Year:"):
                year = line.split(":", 1)[1].strip()
                if year.lower() != "none" and year.lower() != "":
                    # Extract year number - try to find any 4-digit number
                    year_match = re.search(r"(\d{4})", year)
                    if year_match:
                        entities["year"] = int(year_match.group(1))
                        logger.info(f"[LangGraph] Extracted year: {entities['year']}")
                    else:
                        logger.warning(
                            f"[LangGraph] Could not extract year from: {year}"
                        )
                        entities["year"] = None
                else:
                    entities["year"] = None
            elif line.startswith("Title:"):
                title = line.split(":", 1)[1].strip()
                # Handle both "none" and "[none]"
                title_clean = title.strip("[]").lower()
                entities["title"] = (
                    None if title_clean == "none" or title == "" else title
                )
            elif line.startswith("MinRating:"):
                rating = line.split(":", 1)[1].strip()
                if rating.lower() != "none":
                    try:
                        parsed_rating = float(rating)
                        # Cap at 4.5 to avoid overly restrictive filters
                        # Very few movies have 5.0 average rating
                        entities["min_rating"] = min(parsed_rating, 4.5)
                        if parsed_rating > 4.5:
                            logger.info(
                                f"[LangGraph] Capped rating from {parsed_rating} to 4.5 to avoid being too restrictive"
                            )
                    except ValueError:
                        # "best" or "high rated" - set reasonable default
                        entities["min_rating"] = 4.0
                else:
                    entities["min_rating"] = None
            elif line.startswith("Description:"):
                state["analysis"] = line.split(":", 1)[1].strip()

        state["extracted_entities"] = entities
        logger.info(f"[LangGraph] Entities: {entities}")

    except Exception as e:
        logger.error(f"[LangGraph] Error in entity extraction: {e}")
        # Re-raise - let it fail properly
        raise

    return state


def retrieve_movies_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 3: Retrieve movies from database using intent + extracted entities.
    This is the KEY node that combines intent with genre/year/rating filters!
    """
    intent = state["intent"]

    if intent == "off_topic":
        logger.info("[LangGraph] Query is off-topic - skipping movie retrieval")
    else:
        logger.info(f"[LangGraph] Retrieving movies based on intent: {intent}")

    entities = state.get("extracted_entities", {})
    genre = entities.get("genre")
    year = entities.get("year")
    title = entities.get("title")
    min_rating = entities.get("min_rating")

    max_results = state.get("max_results", 10)  # Use from state, default to 10
    movies = []

    try:
        if intent == "top_rated":
            # Top rated movies with optional genre/year filters
            if genre and year:
                logger.info(f"[LangGraph] Searching top-rated {genre} from {year}")
                movies = search_movies(
                    genre=genre,
                    year=year,
                    min_rating=min_rating or 4.0,
                    limit=max_results,
                )
            elif genre:
                logger.info(f"[LangGraph] Searching top-rated {genre} movies")
                movies = search_movies(
                    genre=genre, min_rating=min_rating or 4.0, limit=max_results
                )
            elif year:
                logger.info(f"[LangGraph] Searching top-rated from {year}")
                movies = search_movies(
                    year=year, min_rating=min_rating or 4.0, limit=max_results
                )
            else:
                logger.info("[LangGraph] Searching all-time top-rated")
                movies = get_top_rated_movies(limit=max_results)

        elif intent == "recommendation":
            # Recommendations with optional filters
            logger.info(
                f"[LangGraph] Getting recommendations (genre={genre}, year={year})"
            )
            movies = get_movie_recommendations(
                genre=genre,
                min_year=year,
                max_year=year,
                min_rating=min_rating or 3.5,
                limit=max_results,
            )

        elif intent == "search_by_genre" and genre:
            logger.info(f"[LangGraph] Searching by genre: {genre}")
            movies = get_movies_by_genre(genre, limit=max_results)

        elif intent == "search_by_year" and year:
            logger.info(f"[LangGraph] Searching by year: {year}")
            if genre:
                # Year + genre combination
                movies = search_movies(
                    genre=genre, year=year, min_rating=min_rating, limit=max_results
                )
            else:
                movies = get_movies_by_year(year, limit=max_results)

        elif intent == "movie_info" or intent == "search_by_title":
            if title:
                logger.info(f"[LangGraph] Searching by title: {title}")
                movies = search_movies_by_title(title, limit=5)
            else:
                # Try to extract title from query
                logger.info("[LangGraph] Attempting title extraction from query")
                # Remove common words
                cleaned = re.sub(
                    r"\b(tell me about|about|find|the movie)\b",
                    "",
                    state["query"],
                    flags=re.IGNORECASE,
                ).strip()
                if cleaned:
                    movies = search_movies_by_title(cleaned, limit=5)

        elif intent == "off_topic":
            # Off-topic, nonsensical, or non-movie queries - return empty
            logger.info(
                "[LangGraph] Query is off-topic or nonsensical - returning no movies"
            )
            movies = []

        else:
            # General search - try genre + year combo or title search
            if genre and year:
                logger.info(f"[LangGraph] General search: {genre} from {year}")
                movies = search_movies(
                    genre=genre, year=year, min_rating=min_rating, limit=max_results
                )
            elif genre:
                logger.info(f"[LangGraph] General search: {genre}")
                movies = search_movies(genre=genre, limit=max_results)
            elif year:
                logger.info(f"[LangGraph] General search: year {year}")
                movies = search_movies(year=year, limit=max_results)
            else:
                # Fallback to title search
                logger.info("[LangGraph] Fallback to title search")
                movies = search_movies_by_title(state["query"], limit=max_results)

        state["movies_data"] = movies
        logger.info(f"[LangGraph] Retrieved {len(movies)} movies")

    except Exception as e:
        logger.error(f"[LangGraph] Error retrieving movies: {e}")
        state["movies_data"] = []

    return state


def format_movie_context_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 2: Format the retrieved movie data into a structured context.
    """
    logger.info(
        f"[LangGraph] Formatting context for {len(state['movies_data'])} movies"
    )

    movies = state["movies_data"]

    if not movies:
        state["metadata"] = {"formatted_context": "No movies found."}
        return state

    context_parts = []
    for i, movie in enumerate(movies[:10], 1):
        genres = ", ".join(movie.get("genres", []))
        rating = movie.get("avg_rating", 0)
        rating_count = movie.get("rating_count", 0)
        year = movie.get("year", "Unknown")
        overview = movie.get("overview", "")

        movie_info = f"""Movie {i}: {movie["title"]} ({year})
- Genres: {genres}
- Rating: {rating:.1f}/5.0 ({rating_count} ratings)"""

        if overview:
            movie_info += f"\n- Overview: {overview}"

        context_parts.append(movie_info)

    formatted_context = "\n\n".join(context_parts)
    state["metadata"] = {"formatted_context": formatted_context}

    logger.info("[LangGraph] Context formatted successfully")
    return state


def generate_response_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 3: Generate a conversational response using the LLM.
    """
    logger.info("[LangGraph] Generating conversational response")

    intent = state.get("intent", "general")

    # Handle off-topic queries with a helpful message
    if intent == "off_topic":
        logger.info("[LangGraph] Generating off-topic response")
        state["response"] = (
            "I'm a movie recommendation assistant and I can only help with movie-related questions. "
            "I can help you find movies by genre, year, title, get recommendations, or provide information about specific films. "
            "Would you like to ask me something about movies?"
        )
        return state

    llm = create_llm()
    if not llm:
        state["response"] = _generate_fallback_response(state)
        return state

    try:
        formatted_context = state["metadata"].get(
            "formatted_context", "No context available"
        )
        _ = state["metadata"].get("intent_reasoning", "")

        # Get extracted entities (clean format)
        entities = state.get("extracted_entities", {})
        entity_summary = (
            ", ".join([f"{k}: {v}" for k, v in entities.items() if v])
            if entities
            else "None"
        )

        response_prompt = f"""[CONVERSATIONAL_RESPONSE_GENERATION_TASK]
You are a knowledgeable and friendly movie expert assistant.
Your role is to help users discover and learn about movies.

Guidelines:
1. Be conversational and enthusiastic about movies
2. Base your response ONLY on the provided movie data
3. If asked about a specific movie, focus on that movie
4. For recommendations, explain WHY you're suggesting these movies
5. Mention ratings, genres, and interesting details
6. Keep responses concise but informative (3-5 sentences)
7. If no movies were found, politely suggest alternative searches

Context:
- User Intent: {intent}
- Extracted Filters: {entity_summary}
- User Question: {state["query"]}

Available Movies:
{formatted_context}

Provide a helpful, conversational response about these movies:"""

        # Track LLM call timing and tokens
        start_time = time.time()

        if LLM_PROVIDER == "openai":
            # OpenAI chat format
            prompt = ChatPromptTemplate.from_messages(
                [
                    SystemMessage(content="You are a movie expert assistant."),
                    HumanMessage(content=response_prompt),
                ]
            )
            chain = prompt | llm
            result = chain.invoke({})
            state["response"] = result.content

            # Extract token usage from OpenAI response (handle different LangChain versions)
            try:
                if hasattr(result, "usage_metadata") and result.usage_metadata:
                    input_tokens = result.usage_metadata.get("input_tokens", 0)
                    output_tokens = result.usage_metadata.get("output_tokens", 0)
                elif hasattr(result, "response_metadata") and result.response_metadata:
                    input_tokens = result.response_metadata.get("token_usage", {}).get(
                        "prompt_tokens", 0
                    )
                    output_tokens = result.response_metadata.get("token_usage", {}).get(
                        "completion_tokens", 0
                    )
                else:
                    input_tokens = estimate_tokens(response_prompt)
                    output_tokens = estimate_tokens(state["response"])
            except Exception:
                input_tokens = estimate_tokens(response_prompt)
                output_tokens = estimate_tokens(state["response"])
        else:
            # Ollama simple format
            result = llm.invoke(response_prompt)
            state["response"] = result

            # Estimate tokens for Ollama
            input_tokens = estimate_tokens(response_prompt)
            output_tokens = estimate_tokens(state["response"])

        runtime_ms = (time.time() - start_time) * 1000
        track_llm_call(
            state, "generate_response", input_tokens, output_tokens, runtime_ms
        )

        logger.info(f"[LangGraph] Response generated: {state['response'][:100]}...")

    except Exception as e:
        logger.error(f"[LangGraph] Error generating response: {e}")
        # Re-raise - let it fail properly
        raise

    return state


def quality_check_node(state: MovieQueryState) -> MovieQueryState:
    """
    Node 4: Quality check to ensure response meets criteria.
    """
    logger.info("[LangGraph] Performing quality check")

    response = state["response"]
    movies = state["movies_data"]
    intent = state.get("intent", "general")

    # Basic quality checks
    checks = {
        "has_content": len(response) > 20,
        "not_too_long": len(response) < 1500,
    }

    # For off_topic queries, it's OK to have no movies
    if intent == "off_topic":
        checks["appropriate_off_topic_response"] = (
            "movie" in response.lower() and "help" in response.lower()
        )
    else:
        # For movie queries, check if movies were found and mentioned
        checks["has_movies"] = len(movies) > 0
        if movies:
            checks["mentions_movies"] = any(
                movie["title"].lower() in response.lower() for movie in movies[:3]
            )
        else:
            # No movies found - response should acknowledge this
            checks["acknowledges_no_results"] = any(
                phrase in response.lower()
                for phrase in [
                    "no movies",
                    "couldn't find",
                    "no results",
                    "try a different",
                ]
            )

    state["metadata"]["quality_checks"] = checks
    all_passed = all(checks.values())

    if not all_passed:
        logger.warning(f"[LangGraph] Quality checks failed: {checks}")
    else:
        logger.info(f"[LangGraph] All quality checks passed: {checks}")

    return state


def _generate_fallback_response(state: MovieQueryState) -> str:
    """Generate a simple fallback response when LLM is unavailable."""
    movies = state["movies_data"]

    if not movies:
        return "I couldn't find any movies matching your query. Please try a different search."

    response_parts = [f"I found {len(movies)} movie(s) for your query:\n"]

    for movie in movies[:5]:
        title = movie["title"]
        year = movie.get("year", "Unknown")
        genres = ", ".join(movie.get("genres", []))
        rating = movie.get("avg_rating", 0)

        movie_line = f"- {title} ({year})"
        if genres:
            movie_line += f" - {genres}"
        if rating > 0:
            movie_line += f" - {rating:.1f}/5.0"

        response_parts.append(movie_line)

    if len(movies) > 5:
        response_parts.append(f"\n...and {len(movies) - 5} more.")

    return "\n".join(response_parts)


def create_movie_query_graph() -> StateGraph:
    """
    Create the LangGraph workflow for processing movie queries.

    The graph flow:
    1. detect_intent -> LLM-based intent detection
    2. analyze_query -> Extract entities (genre, year, title, rating) [SKIPPED for off_topic]
    3. retrieve_movies -> Query database using intent + entities [SKIPPED for off_topic]
    4. format_context -> Format movie data into structured context [SKIPPED for off_topic]
    5. generate_response -> Create conversational response with LLM
    6. quality_check -> Validate response quality
    7. END -> Return final state

    Optimization: Off-topic queries skip directly to generate_response
    """
    workflow = StateGraph(MovieQueryState)

    # Add nodes
    workflow.add_node("detect_intent", detect_intent_node)
    workflow.add_node("analyze_query", analyze_query_node)
    workflow.add_node("retrieve_movies", retrieve_movies_node)
    workflow.add_node("format_context", format_movie_context_node)
    workflow.add_node("generate_response", generate_response_node)
    workflow.add_node("quality_check", quality_check_node)

    # Conditional routing after intent detection
    def route_after_intent(state: MovieQueryState) -> str:
        """Route to generate_response for off_topic, otherwise analyze_query."""
        if state["intent"] == "off_topic":
            return "generate_response"
        return "analyze_query"

    # Define edges (flow)
    workflow.set_entry_point("detect_intent")
    workflow.add_conditional_edges(
        "detect_intent",
        route_after_intent,
        {"analyze_query": "analyze_query", "generate_response": "generate_response"},
    )
    workflow.add_edge("analyze_query", "retrieve_movies")
    workflow.add_edge("retrieve_movies", "format_context")
    workflow.add_edge("format_context", "generate_response")
    workflow.add_edge("generate_response", "quality_check")
    workflow.add_edge("quality_check", END)

    return workflow.compile()


# Global graph instance
_graph = None


def get_graph() -> StateGraph:
    """Get or create the graph instance."""
    global _graph
    if _graph is None:
        _graph = create_movie_query_graph()
        logger.info("[LangGraph] Movie query graph initialized")
    return _graph


def generate_response_with_langgraph(
    query: str,
    movies_data: List[Dict] = None,
    intent: str = "general",
    confidence: float = 0.5,
    max_results: int = 10,
) -> Dict:
    """
    Generate a conversational response using LangGraph workflow.

    This is the main entry point for the LangGraph service.
    Movies will be retrieved automatically by the workflow based on intent + entities!

    Args:
        query: The user's natural language query
        movies_data: (DEPRECATED) Movies will be retrieved by workflow. Pass None or [].
        intent: (DEPRECATED) Intent will be detected by workflow
        confidence: (DEPRECATED) Confidence will be determined by workflow
        max_results: Maximum number of movies to retrieve (default: 10)

    Returns:
        Dict with keys:
            - response: Natural language response string
            - movies: List of movies retrieved by workflow
            - intent: Detected intent
            - confidence: Confidence score
    """
    logger.info(f"[LangGraph] Processing query: '{query}' (max_results={max_results})")
    logger.info(
        "[LangGraph] Movies will be retrieved by workflow based on detected intent + entities"
    )

    try:
        # Initialize state - movies will be retrieved in the workflow!
        initial_state: MovieQueryState = {
            "query": query,
            "movies_data": movies_data
            or [],  # Empty, will be populated by retrieve_movies node
            "intent": intent,  # Will be overridden by detect_intent node
            "confidence": confidence,  # Will be overridden by detect_intent node
            "analysis": "",
            "response": "",
            "metadata": {},
            "max_results": max_results,  # Pass through to retrieve_movies_node
            "extracted_entities": {},
            "statistics": {  # Initialize statistics tracking
                "components": {},
                "total_tokens": {"input": 0, "output": 0, "total": 0},
                "total_runtime_ms": 0,
            },
        }

        # Execute the graph
        graph = get_graph()
        final_state = graph.invoke(initial_state)

        logger.info("[LangGraph] Graph execution completed")
        logger.info(
            f"[LangGraph] Returning {len(final_state['movies_data'])} movies from workflow"
        )

        # Log statistics
        stats = final_state.get("statistics", {})
        logger.info(f"[LangGraph] Token usage: {stats.get('total_tokens', {})}")
        logger.info(
            f"[LangGraph] Total runtime: {stats.get('total_runtime_ms', 0):.2f}ms"
        )

        # Return complete result with movies from workflow
        return {
            "response": final_state["response"],
            "movies": final_state["movies_data"],
            "intent": final_state["intent"],
            "confidence": final_state["confidence"],
            "statistics": final_state.get("statistics", {}),
        }

    except Exception as e:
        logger.error(f"[LangGraph] Error in graph execution: {e}")
        # Re-raise - API will handle appropriate error code
        raise


def is_langgraph_available() -> bool:
    """Check if LangGraph service is available."""
    try:
        if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
            return True
        elif LLM_PROVIDER == "ollama":
            # Check if Ollama is accessible
            import requests

            response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=2)
            return response.status_code == 200
        return False
    except Exception as e:
        logger.error(f"[LangGraph] Availability check failed: {e}")
        return False
