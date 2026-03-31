from datetime import datetime, timezone

import pandas as pd

from data.models import OHLCV, Alert

VOLUME_SPIKE_MULTIPLIER = 2.5  # current volume > 2.5x rolling average → spike
PRICE_DROP_THRESHOLD = -0.03   # -3% in a single candle
PRICE_PUMP_THRESHOLD = 0.05    # +5% in a single candle


def detect_anomalies(symbol: str, candles: list[OHLCV]) -> list[Alert]:
    if len(candles) < 20:
        return []

    df = pd.DataFrame([c.model_dump() for c in candles])
    alerts: list[Alert] = []
    now = datetime.now(timezone.utc)

    # Volume spike: compare last candle to rolling average of the previous ones
    avg_volume = df["volume"].iloc[:-1].mean()
    current_volume = df["volume"].iloc[-1]
    if avg_volume > 0 and current_volume > avg_volume * VOLUME_SPIKE_MULTIPLIER:
        ratio = current_volume / avg_volume
        alerts.append(
            Alert(
                symbol=symbol,
                alert_type="volume_spike",
                message=(
                    f"Volume spike on {symbol}: {ratio:.1f}x average "
                    f"({current_volume:,.0f} vs avg {avg_volume:,.0f})"
                ),
                timestamp=now,
            )
        )

    # Single-candle price change
    prev_close = df["close"].iloc[-2]
    current_close = df["close"].iloc[-1]
    change = (current_close - prev_close) / prev_close

    if change <= PRICE_DROP_THRESHOLD:
        alerts.append(
            Alert(
                symbol=symbol,
                alert_type="price_drop",
                message=f"Sharp drop on {symbol}: {change:.2%} → ${current_close:,.2f}",
                timestamp=now,
            )
        )
    elif change >= PRICE_PUMP_THRESHOLD:
        alerts.append(
            Alert(
                symbol=symbol,
                alert_type="price_pump",
                message=f"Sharp pump on {symbol}: +{change:.2%} → ${current_close:,.2f}",
                timestamp=now,
            )
        )

    return alerts
