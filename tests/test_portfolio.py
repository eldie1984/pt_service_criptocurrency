import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock
from datetime import datetime


@pytest.mark.portfolio
@pytest.mark.unit
def test_get_portfolio_empty(client, mock_user_headers):
    """Test getting empty portfolio for new user."""
    response = client.get("/api/portfolio", headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    
    portfolio = data["data"]
    assert portfolio["user_id"] == "test-user-123"
    assert len(portfolio["holdings"]) == 0
    assert portfolio["total_value"] == 0.0
    assert portfolio["total_invested"] == 0.0


@pytest.mark.portfolio
@pytest.mark.unit
def test_get_portfolio_with_holdings(client, mock_user_headers, sample_portfolio_data):
    """Test getting portfolio with existing holdings."""
    # Setup portfolio data
    from app.routers.portfolio import user_portfolios
    user_portfolios["test-user-123"] = sample_portfolio_data
    
    response = client.get("/api/portfolio", headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    
    portfolio = data["data"]
    assert len(portfolio["holdings"]) == 2
    assert portfolio["total_invested"] == 25000.0
    assert portfolio["total_value"] > 0  # Should be calculated


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.calculate_portfolio_value')
def test_add_holding_new(mock_calculate, client, mock_user_headers):
    """Test adding a new holding to portfolio."""
    mock_calculate.return_value = []
    
    holding_data = {
        "symbol": "BTC",
        "quantity": 1.0,
        "buy_price": 45000.0
    }
    
    response = client.post("/api/portfolio/holdings", json=holding_data, headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Holding added successfully"
    assert data["data"]["symbol"] == "BTC"
    assert data["data"]["quantity"] == 1.0
    assert data["data"]["buy_price"] == 45000.0


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.calculate_portfolio_value')
def test_add_holding_existing(mock_calculate, client, mock_user_headers, sample_portfolio_data):
    """Test adding to an existing holding (should average the price)."""
    from app.routers.portfolio import user_portfolios
    user_portfolios["test-user-123"] = sample_portfolio_data
    mock_calculate.return_value = []
    
    holding_data = {
        "symbol": "BTC",  # Existing holding
        "quantity": 0.5,
        "buy_price": 50000.0
    }
    
    response = client.post("/api/portfolio/holdings", json=holding_data, headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    
    # Check that the holding was updated with averaged price
    from app.routers.portfolio import user_portfolios
    portfolio = user_portfolios["test-user-123"]
    btc_holding = None
    for holding in portfolio["holdings"]:
        if holding["symbol"] == "BTC":
            btc_holding = holding
            break
    
    assert btc_holding is not None
    assert btc_holding["quantity"] == 1.0  # 0.5 + 0.5
    # Average price should be (0.5*40000 + 0.5*50000) / 1.0 = 45000
    assert btc_holding["average_buy_price"] == 45000.0


@pytest.mark.portfolio
@pytest.mark.unit
def test_add_holding_invalid_data(client, mock_user_headers):
    """Test adding holding with invalid data."""
    invalid_data = {
        "symbol": "BTC"
        # Missing quantity and buy_price
    }
    
    response = client.post("/api/portfolio/holdings", json=invalid_data, headers=mock_user_headers)
    assert response.status_code == 422  # Validation error


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.calculate_portfolio_value')
def test_update_holding(mock_calculate, client, mock_user_headers, sample_portfolio_data):
    """Test updating an existing holding."""
    from app.routers.portfolio import user_portfolios
    user_portfolios["test-user-123"] = sample_portfolio_data
    mock_calculate.return_value = []
    
    update_data = {
        "quantity": 1.5,
        "buy_price": 42000.0
    }
    
    response = client.put("/api/portfolio/holdings/BTC", json=update_data, headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Holding updated successfully"
    assert data["data"]["quantity"] == 1.5
    assert data["data"]["average_buy_price"] == 42000.0


@pytest.mark.portfolio
@pytest.mark.unit
def test_update_holding_not_found(client, mock_user_headers):
    """Test updating a holding that doesn't exist."""
    update_data = {
        "quantity": 1.0,
        "buy_price": 45000.0
    }
    
    response = client.put("/api/portfolio/holdings/INVALID", json=update_data, headers=mock_user_headers)
    assert response.status_code == 404
    assert "Holding not found" in response.json()["detail"]


@pytest.mark.portfolio
@pytest.mark.unit
def test_update_holding_portfolio_not_found(client, mock_user_headers):
    """Test updating holding when portfolio doesn't exist."""
    # Use different user ID
    headers = {"X-User-ID": "different-user", "X-User-Name": "test@example.com"}
    
    update_data = {
        "quantity": 1.0,
        "buy_price": 45000.0
    }
    
    response = client.put("/api/portfolio/holdings/BTC", json=update_data, headers=headers)
    assert response.status_code == 404
    assert "Portfolio not found" in response.json()["detail"]


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.calculate_portfolio_value')
def test_delete_holding(mock_calculate, client, mock_user_headers, sample_portfolio_data):
    """Test deleting a holding from portfolio."""
    from app.routers.portfolio import user_portfolios
    user_portfolios["test-user-123"] = sample_portfolio_data
    mock_calculate.return_value = []
    
    response = client.delete("/api/portfolio/holdings/BTC", headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert data["message"] == "Holding removed successfully"
    assert data["data"]["symbol"] == "BTC"
    
    # Verify holding was removed
    portfolio = user_portfolios["test-user-123"]
    assert len(portfolio["holdings"]) == 1  # Should be 1 after deletion
    assert all(h["symbol"] != "BTC" for h in portfolio["holdings"])


@pytest.mark.portfolio
@pytest.mark.unit
def test_delete_holding_not_found(client, mock_user_headers):
    """Test deleting a holding that doesn't exist."""
    response = client.delete("/api/portfolio/holdings/INVALID", headers=mock_user_headers)
    assert response.status_code == 404
    assert "Holding not found" in response.json()["detail"]


@pytest.mark.portfolio
@pytest.mark.unit
def test_get_portfolio_performance_empty(client, mock_user_headers):
    """Test getting performance metrics for empty portfolio."""
    response = client.get("/api/portfolio/performance", headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    
    performance = data["data"]
    assert performance["total_value"] == 0.0
    assert performance["total_invested"] == 0.0
    assert performance["total_profit_loss"] == 0.0
    assert performance["holding_count"] == 0
    assert performance["best_performer"] is None
    assert performance["worst_performer"] is None


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.calculate_portfolio_value')
def test_get_portfolio_performance_with_holdings(mock_calculate, client, mock_user_headers, sample_portfolio_data):
    """Test getting performance metrics with holdings."""
    from app.routers.portfolio import Holding
    from app.routers.portfolio import user_portfolios
    
    user_portfolios["test-user-123"] = sample_portfolio_data
    
    # Mock calculated holdings with profit/loss
    mock_holdings = [
        Holding(
            symbol="BTC",
            name="Bitcoin",
            quantity=0.5,
            average_buy_price=40000.0,
            current_price=45000.0,
            value_usd=22500.0,
            profit_loss=2500.0,
            profit_loss_percentage=12.5
        ),
        Holding(
            symbol="ETH",
            name="Ethereum",
            quantity=2.0,
            average_buy_price=2500.0,
            current_price=2400.0,
            value_usd=4800.0,
            profit_loss=-200.0,
            profit_loss_percentage=-4.0
        )
    ]
    mock_calculate.return_value = mock_holdings
    
    response = client.get("/api/portfolio/performance", headers=mock_user_headers)
    assert response.status_code == 200
    
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    
    performance = data["data"]
    assert performance["total_value"] == 27300.0  # 22500 + 4800
    assert performance["total_invested"] == 25000.0
    assert performance["total_profit_loss"] == 2300.0
    assert performance["holding_count"] == 2
    assert performance["best_performer"]["symbol"] == "BTC"
    assert performance["worst_performer"]["symbol"] == "ETH"


@pytest.mark.portfolio
@pytest.mark.unit
def test_get_user_from_request():
    """Test user extraction from request headers."""
    from fastapi import Request
    from app.routers.portfolio import get_user_from_request
    
    # Mock request with X-User-ID header
    mock_request = Mock(spec=Request)
    mock_request.headers = {"X-User-ID": "user123", "X-User-Name": "test@example.com"}
    
    user_id = get_user_from_request(mock_request)
    assert user_id == "user123"
    
    # Mock request without X-User-ID header (should fallback to username)
    mock_request.headers = {"X-User-Name": "test@example.com"}
    
    user_id = get_user_from_request(mock_request)
    assert user_id == "test@example.com"
    
    # Mock request with no headers (should return anonymous)
    mock_request.headers = {}
    
    user_id = get_user_from_request(mock_request)
    assert user_id == "anonymous"


@pytest.mark.portfolio
@pytest.mark.unit
@patch('app.routers.portfolio.get_prices')
def test_calculate_portfolio_value(mock_get_prices):
    """Test portfolio value calculation."""
    from app.routers.portfolio import calculate_portfolio_value, Holding
    from fastapi import Request
    
    holdings = [
        Holding(symbol="BTC", name="Bitcoin", quantity=1.0, average_buy_price=40000.0),
        Holding(symbol="ETH", name="Ethereum", quantity=2.0, average_buy_price=2500.0)
    ]
    
    # Mock price response
    mock_price_response = Mock()
    mock_price_response.data = [
        Mock(symbol="BTC", price=45000.0),
        Mock(symbol="ETH", price=3000.0)
    ]
    mock_get_prices.return_value = mock_price_response
    
    result = asyncio.run(calculate_portfolio_value(holdings))
    
    assert len(result) == 2
    
    # Check BTC holding
    btc_holding = next(h for h in result if h.symbol == "BTC")
    assert btc_holding.current_price == 45000.0
    assert btc_holding.value_usd == 45000.0
    assert btc_holding.profit_loss == 5000.0
    assert btc_holding.profit_loss_percentage == 12.5
    
    # Check ETH holding
    eth_holding = next(h for h in result if h.symbol == "ETH")
    assert eth_holding.current_price == 3000.0
    assert eth_holding.value_usd == 6000.0
    assert eth_holding.profit_loss == 1000.0
    assert eth_holding.profit_loss_percentage == 20.0


@pytest.mark.portfolio
@pytest.mark.unit
def test_holding_model_validation():
    """Test Holding model validation."""
    from app.routers.portfolio import Holding
    from datetime import datetime
    
    holding = Holding(
        symbol="BTC",
        name="Bitcoin",
        quantity=1.0,
        average_buy_price=45000.0,
        current_price=50000.0,
        value_usd=50000.0,
        profit_loss=5000.0,
        profit_loss_percentage=11.11
    )
    
    assert holding.symbol == "BTC"
    assert holding.quantity == 1.0
    assert holding.average_buy_price == 45000.0
    assert holding.current_price == 50000.0


@pytest.mark.portfolio
@pytest.mark.unit
def test_portfolio_model_validation():
    """Test Portfolio model validation."""
    from app.routers.portfolio import Portfolio, Holding
    from datetime import datetime
    
    holdings = [
        Holding(symbol="BTC", name="Bitcoin", quantity=1.0, average_buy_price=45000.0)
    ]
    
    portfolio = Portfolio(
        user_id="user123",
        holdings=holdings,
        total_value=50000.0,
        total_invested=45000.0,
        total_profit_loss=5000.0,
        total_profit_loss_percentage=11.11,
        last_updated=datetime.utcnow()
    )
    
    assert portfolio.user_id == "user123"
    assert len(portfolio.holdings) == 1
    assert portfolio.total_value == 50000.0
    assert portfolio.total_profit_loss_percentage == 11.11
