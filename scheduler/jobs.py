import asyncio
import logging

from ai.explainer import explain_signal
from alerts.telegram import send_alert, send_signal
from analysis.anomaly import detect_anomalies
from analysis.signals import generate_signal
from config import Settings
from data.binance_client import BinanceClient
from data.models import SignalDirection
from data.sentiment_client import fetch_sentiment
from data.stock_client import fetch_market_context

logger = logging.getLogger(__name__)


async def analyze_symbol(symbol: str, client: BinanceClient, settings: Settings) -> None:
    try:
        candles, sentiment, market_context = await asyncio.gather(
            client.get_ohlcv(symbol, settings.interval),
            fetch_sentiment(symbol),
            fetch_market_context(),
        )

        # Anomaly detection — always alert when triggered
        for anomaly in detect_anomalies(symbol, candles):
            logger.info("Anomaly on %s: %s", symbol, anomaly.alert_type)
            await send_alert(anomaly, settings.telegram_chat_id, settings.telegram_bot_token)

        # Signal generation — only alert on BUY or SELL
        signal = generate_signal(symbol, candles)
        signal.sentiment = sentiment
        signal.market_context = market_context

        logger.info(
            "Signal for %s: %s (confidence %.0f%%) | F&G: %s | Reddit: %.2f",
            symbol,
            signal.direction.value,
            signal.confidence * 100,
            sentiment.fear_greed_value,
            sentiment.reddit_score or 0.0,
        )

        if signal.direction != SignalDirection.HOLD:
            if settings.anthropic_api_key:
                try:
                    signal.explanation = await explain_signal(
                        signal, candles, settings.anthropic_api_key
                    )
                except Exception:
                    logger.warning("AI explanation unavailable for %s, sending signal without it", symbol)
            await send_signal(signal, settings.telegram_chat_id, settings.telegram_bot_token)

    except Exception:
        logger.exception("Error while analyzing %s", symbol)
