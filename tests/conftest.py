import pytest
import asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient
from unittest.mock import Mock, patch
import tempfile
import os
from datetime import datetime, timedelta

from app.main import app
from app.config import settings


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Create an async test client for the FastAPI app."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    with patch.object(settings, 'COINGECKO_API_URL', 'https://api.coingecko.com/api/v3'), \
         patch.object(settings, 'COINMARKETCAP_API_URL', 'https://pro-api.coinmarketcap.com/v1'), \
         patch.object(settings, 'COINMARKETCAP_API_KEY', 'test-api-key'), \
         patch.object(settings, 'CACHE_TTL_SECONDS', 60):
        yield settings


@pytest.fixture
def mock_price_data():
    """Sample price data for testing."""
    return {
        "bitcoin": {
            "usd": 45000.0,
            "usd_24h_change": 2.5,
            "usd_7d_change": 5.2,
            "usd_market_cap": 850000000000,
            "usd_24h_vol": 25000000000
        },
        "ethereum": {
            "usd": 3000.0,
            "usd_24h_change": 1.8,
            "usd_7d_change": 3.1,
            "usd_market_cap": 360000000000,
            "usd_24h_vol": 15000000000
        }
    }


@pytest.fixture
def mock_user_headers():
    """Mock user headers for testing."""
    return {
        "X-User-ID": "test-user-123",
        "X-User-Name": "testuser@example.com"
    }


@pytest.fixture
def sample_portfolio_data():
    """Sample portfolio data for testing."""
    return {
        "holdings": [
            {
                "symbol": "BTC",
                "name": "Bitcoin",
                "quantity": 0.5,
                "average_buy_price": 40000.0
            },
            {
                "symbol": "ETH",
                "name": "Ethereum",
                "quantity": 2.0,
                "average_buy_price": 2500.0
            }
        ],
        "total_invested": 25000.0,
        "last_updated": datetime.utcnow()
    }


@pytest.fixture
def mock_http_response():
    """Mock HTTP response for external API calls."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"data": "test"}
    return mock_response
