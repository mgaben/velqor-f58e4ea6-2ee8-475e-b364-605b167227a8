# Movie AI API Tests

Comprehensive test suite for the Movie AI API application.

## Test Structure

```
tests/
├── conftest.py                    # Pytest fixtures and configuration
├── test_api.py                    # Basic API endpoint tests
├── test_api_integration.py        # Integration tests for full workflows
├── test_cache.py                  # Cache utility tests
├── test_database_queries.py       # Database query function tests
├── test_langgraph_service.py      # LangGraph workflow tests
└── test_queries.py                # Query processing tests
```

## Running Tests

### Run All Tests

```bash
# From project root
pytest

# With coverage
pytest --cov=app --cov-report=html

# With verbose output
pytest -v

# With output capture disabled (see print statements)
pytest -s
```

### Run Specific Test Files

```bash
# Run API tests only
pytest tests/test_api.py

# Run integration tests only
pytest tests/test_api_integration.py

# Run LangGraph tests only
pytest tests/test_langgraph_service.py
```

### Run Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run only integration tests
pytest -m integration

# Skip tests requiring LLM
pytest -m "not requires_llm"

# Skip tests requiring Redis
pytest -m "not requires_redis"
```

### Run Specific Test Classes or Functions

```bash
# Run specific test class
pytest tests/test_api_integration.py::TestHealthAndStatus

# Run specific test function
pytest tests/test_api.py::test_health_endpoint

# Run tests matching pattern
pytest -k "health"
```

## Test Categories

### Unit Tests (`test_*.py`)
- Fast, isolated tests
- Mock external dependencies
- Test individual functions and methods
- Run frequently during development

### Integration Tests (`test_api_integration.py`)
- Test full workflows and API endpoints
- May interact with database
- Test edge cases and error handling
- Run before commits

## Environment Setup

### For Local Testing

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
pip install pytest pytest-cov pytest-asyncio

# Set environment variables
export LLM_PROVIDER=openai
export OPENAI_API_KEY=your-test-key
export ENABLE_SEMANTIC_CACHE=false
```

### For CI/CD

Tests are designed to work without external dependencies:
- LLM calls are mocked
- Redis is optional (tests pass without it)
- Database queries are mocked

## Test Coverage

Current test coverage areas:

✅ **API Endpoints**
- Health check
- Root endpoint
- Genres listing
- Movies listing with filters
- Top-rated movies
- Natural language queries

✅ **Query Processing**
- Intent detection
- Entity extraction
- Response generation
- Year extraction
- Genre extraction

✅ **Database Queries**
- Top-rated movies
- Movies by genre
- Movies by year
- Title search
- General search
- Caching behavior

✅ **LangGraph Workflows**
- Node execution
- State management
- Intent detection
- Entity extraction
- Response generation

✅ **Caching**
- Semantic cache setup
- Cache configuration
- Cache clearing
- LRU caching

✅ **Error Handling**
- Invalid inputs
- Missing fields
- Database errors
- LLM unavailability

## Writing New Tests

### Example Unit Test

```python
def test_my_function():
    """Test my function with specific input."""
    result = my_function("test input")
    assert result == "expected output"
```

### Example Test with Mock

```python
@patch('module.dependency')
def test_with_mock(mock_dep):
    """Test function with mocked dependency."""
    mock_dep.return_value = "mocked value"
    result = function_using_dependency()
    assert result == "expected"
```

### Example Fixture Usage

```python
def test_with_fixture(sample_movie_data):
    """Test using predefined fixture."""
    assert len(sample_movie_data) > 0
    assert sample_movie_data[0]["title"] == "The Shawshank Redemption"
```

### Example Parametrized Test

```python
@pytest.mark.parametrize("input,expected", [
    ("2020", 2020),
    ("1999", 1999),
    ("no year", None),
])
def test_year_extraction(input, expected):
    """Test year extraction with various inputs."""
    result = extract_year(input)
    assert result == expected
```

## Best Practices

1. **Test Naming**: Use descriptive names that explain what is being tested
   - ✅ `test_query_endpoint_with_empty_string`
   - ❌ `test_1`

2. **Arrange-Act-Assert**: Follow the AAA pattern
   ```python
   def test_example():
       # Arrange - set up test data
       data = create_test_data()

       # Act - perform the action
       result = process_data(data)

       # Assert - verify the result
       assert result == expected_value
   ```

3. **Isolation**: Each test should be independent
   - Don't rely on test execution order
   - Clean up after tests
   - Use fixtures for setup/teardown

4. **Mock External Dependencies**:
   - Database connections
   - LLM API calls
   - Redis connections
   - File system operations

5. **Test Edge Cases**:
   - Empty inputs
   - None values
   - Very large inputs
   - Invalid data types
   - Boundary conditions

## Continuous Integration

Tests run automatically on:
- Every commit (via pre-commit hooks)
- Pull requests
- Before deployment

### CI Configuration Example

```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: pytest --cov=app --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

## Debugging Failed Tests

### View detailed output
```bash
pytest -vv -s
```

### Run with debugger
```bash
pytest --pdb
```

### Show only failed tests
```bash
pytest --lf  # last failed
pytest --ff  # failed first
```

### Generate HTML report
```bash
pytest --html=report.html --self-contained-html
```

## Contributing

When adding new features:
1. Write tests first (TDD)
2. Ensure tests pass locally
3. Add integration tests for new endpoints
4. Update this README if needed
5. Maintain >80% code coverage

## Troubleshooting

### Tests Failing Due to Missing Dependencies

```bash
pip install pytest pytest-asyncio pytest-cov httpx
```

### Database Connection Errors

Tests use mocked database connections. If seeing real DB errors:
- Check imports in test files
- Verify mocks are properly configured
- Ensure `conftest.py` fixtures are loaded

### Import Errors

```bash
# Ensure project root is in Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Or run from project root
cd /path/to/project
pytest
```

## Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Testing FastAPI](https://fastapi.tiangolo.com/tutorial/testing/)
- [Python unittest.mock](https://docs.python.org/3/library/unittest.mock.html)
