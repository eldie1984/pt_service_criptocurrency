# Cryptocurrency Service Testing

This document provides comprehensive testing guidelines for the Cryptocurrency service.

## Test Structure

```
tests/
├── conftest.py              # Shared fixtures and utilities
├── test_main.py            # Main application tests
├── test_prices.py          # Price endpoint tests
└── test_portfolio.py       # Portfolio management tests
```

## Running Tests

### Prerequisites
- Python 3.11+
- Internet connection (for external API mocking tests)

### Installation
```bash
make install-dev
```

### Running All Tests
```bash
make test
# or
pytest
```

### Running Specific Test Categories
```bash
# Unit tests only
make test-unit
# or
pytest -m unit

# Integration tests only
make test-integration
# or
pytest -m integration

# Price related tests
pytest -m prices

# Portfolio related tests
pytest -m portfolio
```

### With Coverage
```bash
make test-all
# or
pytest --cov=app --cov-report=html --cov-report=term-missing
```

## Test Categories

### Unit Tests (`@pytest.mark.unit`)
- Test individual functions and methods
- Mock external API calls
- Test data models and validation
- Fast and isolated

### Integration Tests (`@pytest.mark.integration`)
- Test complete workflows
- Real API interactions (mocked)
- Portfolio operations
- Price fetching workflows

### Specialized Markers
- `@pytest.mark.prices` - Price fetching and caching tests
- `@pytest.mark.portfolio` - Portfolio management tests
- `@pytest.mark.slow` - Tests that involve external API calls

## Key Test Areas

### Price Tests (`test_prices.py`)
- **Price fetching**: Test CoinGecko and CoinMarketCap API integration
- **Caching**: Verify in-memory caching behavior
- **Fallback**: Test mock data fallback when APIs fail
- **Validation**: Test input validation and error handling
- **Symbols**: Test supported symbols and symbol conversion

#### Key Test Cases
- Default symbol selection
- Custom symbol lists
- API timeout handling
- Invalid API responses
- Cache TTL behavior
- Symbol case sensitivity

### Portfolio Tests (`test_portfolio.py`)
- **CRUD Operations**: Create, read, update, delete holdings
- **Calculations**: Portfolio value and profit/loss calculations
- **User Management**: Multi-user portfolio isolation
- **Validation**: Input validation and error handling

#### Key Test Cases
- Empty portfolio handling
- Adding new holdings
- Updating existing holdings (price averaging)
- Deleting holdings
- Portfolio performance metrics
- User isolation

## Mocking Strategy

### External APIs
```python
@patch('app.routers.prices.httpx.AsyncClient')
def test_price_fetching(mock_async_client):
    # Mock API responses
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"bitcoin": {"usd": 45000}}
```

### Price Data
- Use realistic price data
- Test various market conditions
- Include edge cases (zero prices, negative changes)

### Portfolio Data
- Test different portfolio compositions
- Various holding quantities and prices
- Edge cases (empty portfolios, large numbers)

## Data Models Testing

### PriceResponse Model
```python
def test_price_response_model():
    price = CryptoPrice(
        symbol="BTC",
        name="Bitcoin",
        price=45000.0,
        change_24h=2.5,
        last_updated=datetime.utcnow()
    )
    response = PriceResponse(
        success=True,
        data=[price],
        timestamp=datetime.utcnow()
    )
```

### Holding Model
```python
def test_holding_model():
    holding = Holding(
        symbol="BTC",
        name="Bitcoin",
        quantity=1.0,
        average_buy_price=40000.0
    )
```

## Coverage Requirements

- Minimum 80% code coverage
- Focus on critical paths:
  - Price fetching logic
  - Caching mechanisms
  - Portfolio calculations
  - Error handling
  - Data validation

## Performance Testing

### Caching Performance
- Test cache hit/miss ratios
- Verify cache TTL behavior
- Test concurrent requests

### API Rate Limiting
- Test handling of API rate limits
- Verify fallback behavior
- Test timeout scenarios

## Error Handling Tests

### API Errors
- Network timeouts
- Invalid API responses
- Rate limiting
- Service unavailable

### Data Errors
- Invalid symbols
- Malformed API responses
- Missing required fields

### Business Logic Errors
- Insufficient portfolio data
- Invalid calculation inputs
- User permission errors

## CI/CD Integration

Tests run automatically on:
- Pull requests to `main` and `develop` branches
- Pushes to `main` and `develop` branches

### GitHub Actions Workflow
- No external services required (all mocked)
- Runs full test suite with coverage
- Uploads coverage to Codecov

## Best Practices

### Test Organization
- Group related tests in classes
- Use descriptive test method names
- Follow Arrange-Act-Assert pattern
- Keep tests independent

### Fixtures Usage
```python
@pytest.fixture
def mock_price_data():
    return {
        "bitcoin": {"usd": 45000, "usd_24h_change": 2.5},
        "ethereum": {"usd": 3000, "usd_24h_change": 1.8}
    }
```

### Assertions
- Be specific with expected values
- Test both success and failure cases
- Verify response structure
- Check error messages

## Debugging Tests

### Running Individual Tests
```bash
pytest tests/test_prices.py::test_get_prices_default_symbols -v
```

### Debugging with pdb
```bash
pytest --pdb tests/test_prices.py::test_get_prices_default_symbols
```

### Verbose Output
```bash
pytest -v -s tests/test_prices.py
```

## Troubleshooting

### Common Issues
1. **Import errors**: Verify dependencies are installed
2. **Async test errors**: Ensure proper async/await usage
3. **Mocking issues**: Check patch paths and mock setup
4. **Time-related tests**: Handle datetime comparisons carefully

### Test Data Management
- Use consistent test data across tests
- Clean up state between tests
- Use factories for complex objects

## Contributing

When adding new features:
1. Write comprehensive tests
2. Ensure coverage remains above 80%
3. Add appropriate test markers
4. Update this documentation
5. Test edge cases and error conditions

### Test Checklist
- [ ] Unit tests for new functions
- [ ] Integration tests for workflows
- [ ] Error handling tests
- [ ] Edge case tests
- [ ] Performance considerations
- [ ] Documentation updates
