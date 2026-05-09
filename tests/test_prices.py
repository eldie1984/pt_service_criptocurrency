import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock, AsyncMock
import httpx
from datetime import datetime


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_get_prices_default_symbols(mock_async_client, client, mock_price_data):
    """Test getting prices with default symbols."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_price_data
    
    mock_client_instance = AsyncMock()
    mock_client_instance.request.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    response = client.get("/api/prices")
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert "timestamp" in data
    assert len(data["data"]) > 0


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_get_prices_specific_symbols(mock_async_client, client, mock_price_data):
    """Test getting prices for specific symbols."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = mock_price_data
    
    mock_client_instance = AsyncMock()
    mock_client_instance.request.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    response = client.get("/api/prices?symbols=bitcoin,ethereum")
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) <= 2


@pytest.mark.prices
@pytest.mark.unit
def test_get_prices_with_limit(client):
    """Test getting prices with limit parameter."""
    response = client.get("/api/prices?limit=3")
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) <= 3


@pytest.mark.prices
@pytest.mark.unit
def test_get_prices_invalid_limit(client):
    """Test getting prices with invalid limit parameter."""
    response = client.get("/api/prices?limit=0")
    assert response.status_code == 422  # Validation error
    
    response = client.get("/api/prices?limit=101")
    assert response.status_code == 422  # Validation error


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_get_prices_api_error(mock_async_client, client):
    """Test getting prices when external API fails."""
    mock_response = Mock()
    mock_response.status_code = 500
    mock_response.json.return_value = {"error": "API Error"}
    
    mock_client_instance = AsyncMock()
    mock_client_instance.request.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    response = client.get("/api/prices")
    assert response.status_code == 200  # Should fallback to mock data
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_get_prices_timeout(mock_async_client, client):
    """Test getting prices when API times out."""
    mock_client_instance = AsyncMock()
    mock_client_instance.request.side_effect = httpx.TimeoutException("Request timeout")
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    response = client.get("/api/prices")
    assert response.status_code == 200  # Should fallback to mock data
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data


@pytest.mark.prices
@pytest.mark.unit
def test_get_prices_caching(client):
    """Test that price caching works."""
    # First request
    response1 = client.get("/api/prices?symbols=bitcoin")
    assert response1.status_code == 200
    
    # Second request should use cache
    response2 = client.get("/api/prices?symbols=bitcoin")
    assert response2.status_code == 200
    
    # Both responses should have the same timestamp (within cache TTL)
    data1 = response1.json()
    data2 = response2.json()
    assert data1["timestamp"] == data2["timestamp"]


@pytest.mark.prices
@pytest.mark.unit
def test_get_single_price(client):
    """Test getting price for a single cryptocurrency."""
    response = client.get("/api/prices/bitcoin")
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert len(data["data"]) == 1


@pytest.mark.prices
@pytest.mark.unit
def test_get_supported_symbols(client):
    """Test getting list of supported symbols."""
    response = client.get("/api/supported-symbols")
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert len(data["data"]) > 0
    
    # Check structure of symbol data
    for symbol in data["data"]:
        assert "symbol" in symbol
        assert "name" in symbol


@pytest.mark.prices
@pytest.mark.unit
def test_get_mock_prices():
    """Test mock price generation function."""
    from app.routers.prices import get_mock_prices
    
    symbols = ["bitcoin", "ethereum", "invalid"]
    prices = get_mock_prices(symbols)
    
    assert len(prices) == 2  # Only valid symbols should return data
    
    for price in prices:
        assert price.symbol in ["BITCOIN", "ETHEREUM"]
        assert price.price > 0
        assert isinstance(price.change_24h, float)
        assert isinstance(price.last_updated, datetime)


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_fetch_coingecko_prices_success(mock_async_client, mock_settings):
    """Test successful CoinGecko API call."""
    from app.routers.prices import fetch_coingecko_prices
    
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "bitcoin": {"usd": 45000, "usd_24h_change": 2.5},
        "ethereum": {"usd": 3000, "usd_24h_change": 1.8}
    }
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    symbols = ["bitcoin", "ethereum"]
    result = asyncio.run(fetch_coingecko_prices(symbols))
    
    assert "bitcoin" in result
    assert "ethereum" in result
    assert result["bitcoin"]["usd"] == 45000


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_fetch_coingecko_prices_error(mock_async_client, mock_settings):
    """Test CoinGecko API error handling."""
    from app.routers.prices import fetch_coingecko_prices
    
    mock_response = Mock()
    mock_response.status_code = 500
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    symbols = ["bitcoin"]
    result = asyncio.run(fetch_coingecko_prices(symbols))
    
    assert result == {}


@pytest.mark.prices
@pytest.mark.unit
@patch('app.routers.prices.httpx.AsyncClient')
def test_fetch_coinmarketcap_prices_success(mock_async_client, mock_settings):
    """Test successful CoinMarketCap API call."""
    from app.routers.prices import fetch_coinmarketcap_prices
    
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "data": {
            "BTC": {"quote": {"USD": {"price": 45000}}},
            "ETH": {"quote": {"USD": {"price": 3000}}}
        }
    }
    
    mock_client_instance = AsyncMock()
    mock_client_instance.get.return_value = mock_response
    mock_async_client.return_value.__aenter__.return_value = mock_client_instance
    
    symbols = ["BTC", "ETH"]
    result = asyncio.run(fetch_coinmarketcap_prices(symbols))
    
    assert "BTC" in result["data"]
    assert "ETH" in result["data"]


@pytest.mark.prices
@pytest.mark.unit
def test_fetch_coinmarketcap_prices_no_api_key(mock_settings):
    """Test CoinMarketCap API call without API key."""
    from app.routers.prices import fetch_coinmarketcap_prices
    
    with patch.object(settings, 'COINMARKETCAP_API_KEY', None):
        symbols = ["BTC"]
        result = asyncio.run(fetch_coinmarketcap_prices(symbols))
        
        assert result == {}


@pytest.mark.prices
@pytest.mark.unit
def test_price_response_model():
    """Test PriceResponse model validation."""
    from app.routers.prices import PriceResponse, CryptoPrice
    from datetime import datetime
    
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
    
    assert response.success is True
    assert len(response.data) == 1
    assert response.data[0].symbol == "BTC"
    assert isinstance(response.timestamp, datetime)
