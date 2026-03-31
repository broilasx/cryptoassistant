import logging
from concurrent.futures import ThreadPoolExecutor

import yfinance as yf

from data.models import StockData

logger = logging.getLogger(__name__)

_INDICES = [
    ("^GSPC", "S&P 500"),
    ("^IXIC", "NASDAQ"),
    ("^STOXX", "STOXX Europe 600"),
    ("EEM", "Emerging Markets"),
]

_executor = ThreadPoolExecutor(max_workers=4)


def _fetch_one(ticker: str, name: str) -> StockData | None:
    try:
        data = yf.download(ticker, period="6d", interval="1d", progress=False, auto_adjust=True)
        if data.empty or len(data) < 2:
            return None
        close = data["Close"].dropna()
        price = float(close.iloc[-1])
        prev_close = float(close.iloc[-2])
        week_open = float(close.iloc[0])
        change_pct = round((price - prev_close) / prev_close * 100, 2)
        week_change_pct = round((price - week_open) / week_open * 100, 2)
        return StockData(symbol=ticker, name=name, price=price, change_pct=change_pct, week_change_pct=week_change_pct)
    except Exception:
        logger.debug("Stock fetch failed for %s", ticker)
        return None


async def fetch_market_context() -> list[StockData]:
    import asyncio
    loop = asyncio.get_event_loop()
    results = await asyncio.gather(
        *[loop.run_in_executor(_executor, _fetch_one, ticker, name) for ticker, name in _INDICES]
    )
    return [r for r in results if r is not None]
