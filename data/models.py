from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class OHLCV(BaseModel):
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


class SignalDirection(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class SentimentData(BaseModel):
    reddit_score: Optional[float] = None   # -1.0 to 1.0
    reddit_posts: Optional[int] = None
    fear_greed_value: Optional[int] = None  # 0 to 100
    fear_greed_label: Optional[str] = None


class StockData(BaseModel):
    symbol: str
    name: str
    price: float
    change_pct: float   # daily % change
    week_change_pct: float  # 5-day % change


class Signal(BaseModel):
    symbol: str
    direction: SignalDirection
    confidence: float  # 0.0 – 1.0
    reasons: list[str]
    timestamp: datetime
    explanation: Optional[str] = None
    sentiment: Optional[SentimentData] = None
    market_context: Optional[list[StockData]] = None


class Alert(BaseModel):
    symbol: str
    alert_type: str  # "volume_spike" | "price_drop" | "price_pump"
    message: str
    timestamp: datetime
    signal: Optional[Signal] = None
