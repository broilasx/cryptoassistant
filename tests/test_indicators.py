from datetime import datetime, timezone

import pandas as pd
import pytest

from analysis.indicators import bollinger_bands, macd, rsi, to_dataframe
from analysis.signals import generate_signal
from analysis.anomaly import detect_anomalies
from data.models import OHLCV, SignalDirection


def _make_candles(closes: list[float], volumes: list[float] | None = None) -> list[OHLCV]:
    if volumes is None:
        volumes = [1000.0] * len(closes)
    return [
        OHLCV(
            symbol="BTCUSDT",
            timestamp=datetime.now(timezone.utc),
            open=c,
            high=c * 1.01,
            low=c * 0.99,
            close=c,
            volume=v,
        )
        for c, v in zip(closes, volumes)
    ]


# --- indicators ---

def test_rsi_oversold():
    # Steadily declining prices → RSI should be low
    closes = [100 - i for i in range(30)]
    df = to_dataframe(_make_candles(closes))
    result = rsi(df)
    assert result.iloc[-1] < 40


def test_rsi_overbought():
    # Steadily rising prices → RSI should be high
    closes = [100 + i for i in range(30)]
    df = to_dataframe(_make_candles(closes))
    result = rsi(df)
    assert result.iloc[-1] > 60


def test_macd_returns_three_columns():
    closes = [100 + i * 0.5 for i in range(50)]
    df = to_dataframe(_make_candles(closes))
    result = macd(df)
    assert set(result.columns) == {"macd", "signal", "histogram"}


def test_bollinger_bands_upper_gt_lower():
    closes = [100 + (i % 5) for i in range(40)]
    df = to_dataframe(_make_candles(closes))
    result = bollinger_bands(df)
    assert (result["upper"].dropna() > result["lower"].dropna()).all()


# --- signal generation ---

def test_signal_buy_on_oversold():
    closes = [100 - i * 2 for i in range(50)]  # heavy decline → oversold RSI
    signal = generate_signal("BTCUSDT", _make_candles(closes))
    assert signal.direction == SignalDirection.BUY


def test_signal_sell_on_overbought():
    closes = [100 + i * 2 for i in range(50)]  # heavy rise → overbought RSI
    signal = generate_signal("BTCUSDT", _make_candles(closes))
    assert signal.direction == SignalDirection.SELL


def test_signal_has_reasons():
    closes = [100 + (i % 3) for i in range(50)]
    signal = generate_signal("BTCUSDT", _make_candles(closes))
    assert len(signal.reasons) > 0


# --- anomaly detection ---

def test_volume_spike_detected():
    closes = [100.0] * 30
    volumes = [1000.0] * 29 + [5000.0]  # last candle is 5x average
    alerts = detect_anomalies("BTCUSDT", _make_candles(closes, volumes))
    types = [a.alert_type for a in alerts]
    assert "volume_spike" in types


def test_price_drop_detected():
    closes = [100.0] * 29 + [96.0]  # -4% drop on last candle
    alerts = detect_anomalies("BTCUSDT", _make_candles(closes))
    types = [a.alert_type for a in alerts]
    assert "price_drop" in types


def test_no_anomaly_on_normal_data():
    closes = [100.0 + i * 0.1 for i in range(30)]
    alerts = detect_anomalies("BTCUSDT", _make_candles(closes))
    assert alerts == []
