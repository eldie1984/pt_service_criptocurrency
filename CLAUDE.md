# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run the service
python main.py                         # starts on port 3005

# Install dependencies
make install-dev                       # production + test deps

# Run tests
make test                              # all tests with coverage
make test-unit                         # only @pytest.mark.unit tests
make test-integration                  # only @pytest.mark.integration tests
pytest tests/test_prices.py            # single test file
pytest -k "test_get_prices"            # single test by name

# Lint & format
make lint                              # flake8 + mypy
make format                            # black + isort

# Clean build artifacts
make clean
```

Coverage is enforced at 80% (`--cov-fail-under=80` in `pytest.ini`).

## Architecture

FastAPI microservice (port 3005) within a larger Portfolio Tracker mono-repo. It is one of several `Services/` that communicate through HTTP headers (no auth middleware — user identity comes from `X-User-ID` / `X-User-Name` headers forwarded by an upstream gateway).

```
main.py                  # app factory, lifespan, CORS, rate limiting, router inclusion
app/
  config.py              # pydantic-settings Settings singleton (reads .env)
  metrics.py             # Prometheus counters/histograms + MetricsMiddleware (ASGI)
  middleware/
    error_handler.py     # global exception → HTTP response mapping
  routers/
    prices.py            # GET /api/prices, /api/prices/{symbol}, /api/supported-symbols
    portfolio.py         # GET/POST/PUT/DELETE /api/portfolio/holdings, GET /api/portfolio/performance
tests/
  conftest.py            # shared fixtures: TestClient, AsyncClient, mock headers, sample data
```

### Key design decisions

- **Price fallback chain**: CoinGecko (free) → CoinMarketCap (if `COINMARKETCAP_API_KEY` set) → hard-coded mock data. Callers always receive a 200 even when all external APIs fail.
- **In-memory cache**: `price_cache` dict in `prices.py` keyed by sorted symbol list, TTL controlled by `CACHE_TTL_SECONDS` (default 60 s). Not shared across workers — replace with Redis for production.
- **In-memory portfolio store**: `user_portfolios` dict in `portfolio.py` keyed by user ID extracted from request headers. State is lost on restart.
- **CoinGecko symbol mapping**: CoinGecko uses coin _names_ as IDs (e.g. `bitcoin`, `ethereum`), not ticker symbols. The router lowercases the query param and passes it directly — symbols that don't match CoinGecko IDs silently fall back to mock data.

### API response envelope

All endpoints return:
```json
{ "success": true, "data": <payload>, "timestamp": "<iso>" }
```

### Prometheus metrics

`MetricsMiddleware` wraps every ASGI call. Custom metrics are defined in `app/metrics.py` with the `crypto_` prefix. The `/metrics` endpoint returns Prometheus text format.

## Environment variables

See `.env.example`. Required at startup:

| Variable | Default | Notes |
|---|---|---|
| `PORT` | `3005` | |
| `COINGECKO_API_URL` | CoinGecko v3 | |
| `COINMARKETCAP_API_KEY` | — | optional; enables CMC fallback |
| `CACHE_TTL_SECONDS` | `60` | in-memory price cache TTL |
| `RATE_LIMIT_PER_MINUTE` | `60` | slowapi per-IP limit |
