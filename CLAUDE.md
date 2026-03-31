# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Setup
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Run
python main.py

# Test
pytest
pytest tests/test_signals.py::test_rsi_signal -v   # single test

# Lint / format
ruff check .
ruff format --check .
ruff format .                  # apply formatting
```

## Architecture

The app runs a scheduler that periodically fetches Binance data, computes indicators, detects anomalies, generates signals, explains them via Claude, and dispatches Telegram alerts.

**Data flow:**
```
Binance API → OHLCV data → indicators.py → signals.py / anomaly.py → explainer.py (Claude AI) → telegram.py
```

### Module responsibilities

| Path | Responsibility |
|---|---|
| `main.py` | Entry point: initialises config, starts APScheduler and Telegram bot |
| `config.py` | Loads `.env` via `python-dotenv`, exposes a typed `Settings` (Pydantic) object |
| `data/binance_client.py` | Wraps `python-binance` — fetches OHLCV candles, order book, 24h ticker |
| `data/models.py` | Pydantic models: `OHLCV`, `Signal`, `Alert` |
| `analysis/indicators.py` | Computes RSI, MACD, Bollinger Bands using pandas |
| `analysis/signals.py` | Combines indicators into `Signal(direction, confidence, reasons)` |
| `analysis/anomaly.py` | Detects volume spikes and abnormal price drops/pumps |
| `ai/explainer.py` | Calls Anthropic SDK to produce a human-readable explanation for a `Signal` |
| `alerts/telegram.py` | Sends formatted messages to a Telegram chat via `python-telegram-bot` |
| `scheduler/jobs.py` | APScheduler job definitions — one job per monitored symbol/interval |

### Key conventions

- **Config**: all secrets and settings live in `.env` (see `.env.example`). Access them only through the `Settings` object in `config.py`, never read `os.environ` directly elsewhere.
- **Models**: use Pydantic models from `data/models.py` as data contracts between layers. Don't pass raw dicts between modules.
- **AI explainer**: `explainer.py` receives a `Signal` object and returns a plain string. Keep prompts in that file. Use `claude-sonnet-4-6` as the default model.
- **Alerts**: all outbound Telegram messages go through `alerts/telegram.py`. Never call the Telegram API directly from analysis code.
- **Scheduler jobs**: each job in `scheduler/jobs.py` should be a plain async function that orchestrates the full pipeline for one symbol.

## Environment variables (`.env.example`)

```
BINANCE_API_KEY=
BINANCE_API_SECRET=
ANTHROPIC_API_KEY=
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
SYMBOLS=BTCUSDT,ETHUSDT        # comma-separated list to monitor
INTERVAL=15m                   # candle interval
```
