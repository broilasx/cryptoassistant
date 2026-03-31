from datetime import datetime, timezone

from analysis.indicators import bollinger_bands, macd, rsi, to_dataframe
from data.models import OHLCV, Signal, SignalDirection


def generate_signal(symbol: str, candles: list[OHLCV]) -> Signal:
    df = to_dataframe(candles)

    rsi_values = rsi(df)
    macd_values = macd(df)
    bb = bollinger_bands(df)

    current_rsi = rsi_values.iloc[-1]
    current_close = df["close"].iloc[-1]
    current_macd = macd_values["macd"].iloc[-1]
    current_signal_line = macd_values["signal"].iloc[-1]
    prev_macd = macd_values["macd"].iloc[-2]
    prev_signal_line = macd_values["signal"].iloc[-2]

    reasons: list[str] = []
    buy_score = 0
    sell_score = 0

    # RSI
    if current_rsi < 30:
        reasons.append(f"RSI oversold ({current_rsi:.1f})")
        buy_score += 2
    elif current_rsi < 45:
        reasons.append(f"RSI leaning bullish ({current_rsi:.1f})")
        buy_score += 1
    elif current_rsi > 70:
        reasons.append(f"RSI overbought ({current_rsi:.1f})")
        sell_score += 2
    elif current_rsi > 55:
        reasons.append(f"RSI leaning bearish ({current_rsi:.1f})")
        sell_score += 1

    # MACD crossover
    if prev_macd < prev_signal_line and current_macd > current_signal_line:
        reasons.append("MACD bullish crossover")
        buy_score += 2
    elif prev_macd > prev_signal_line and current_macd < current_signal_line:
        reasons.append("MACD bearish crossover")
        sell_score += 2

    # Bollinger Bands
    if current_close < bb["lower"].iloc[-1]:
        reasons.append("Price below lower Bollinger Band")
        buy_score += 1
    elif current_close > bb["upper"].iloc[-1]:
        reasons.append("Price above upper Bollinger Band")
        sell_score += 1

    if buy_score == 0 and sell_score == 0:
        direction = SignalDirection.HOLD
        confidence = 0.0
        reasons.append("No strong signals detected")
    elif buy_score >= sell_score:
        direction = SignalDirection.BUY
        confidence = min(buy_score / 5.0, 1.0)
    else:
        direction = SignalDirection.SELL
        confidence = min(sell_score / 5.0, 1.0)

    return Signal(
        symbol=symbol,
        direction=direction,
        confidence=confidence,
        reasons=reasons,
        timestamp=datetime.now(timezone.utc),
    )
