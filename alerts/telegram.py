from telegram import Bot
from telegram.constants import ParseMode

from data.models import Alert, Signal, SignalDirection, StockData

_DIRECTION_EMOJI = {
    SignalDirection.BUY: "🟢",
    SignalDirection.SELL: "🔴",
    SignalDirection.HOLD: "🟡",
}

_ALERT_EMOJI = {
    "volume_spike": "📊",
    "price_drop": "📉",
    "price_pump": "🚀",
}


def _fear_greed_emoji(value: int) -> str:
    if value <= 25:
        return "😱"
    if value <= 45:
        return "😨"
    if value <= 55:
        return "😐"
    if value <= 75:
        return "😊"
    return "🤑"


def _stock_arrow(change: float) -> str:
    return "▲" if change >= 0 else "▼"


def _format_sentiment(signal: Signal) -> list[str]:
    lines = []
    s = signal.sentiment
    if s is None:
        return lines

    lines.append("")
    lines.append("*Market Sentiment:*")

    if s.fear_greed_value is not None:
        emoji = _fear_greed_emoji(s.fear_greed_value)
        lines.append(f"{emoji} Fear & Greed: {s.fear_greed_value}/100 ({s.fear_greed_label})")

    if s.reddit_score is not None:
        if s.reddit_score > 0.05:
            mood = "Bullish"
        elif s.reddit_score < -0.05:
            mood = "Bearish"
        else:
            mood = "Neutral"
        lines.append(f"💬 Reddit: {mood} ({s.reddit_score:+.2f}, {s.reddit_posts} posts)")

    return lines


def _format_market_context(signal: Signal) -> list[str]:
    lines = []
    if not signal.market_context:
        return lines

    lines.append("")
    lines.append("*Global Markets:*")
    for stock in signal.market_context:
        arrow = _stock_arrow(stock.change_pct)
        week_arrow = _stock_arrow(stock.week_change_pct)
        lines.append(
            f"• {stock.name}: {arrow}{abs(stock.change_pct):.2f}% today | {week_arrow}{abs(stock.week_change_pct):.2f}% week"
        )

    return lines


async def send_signal(signal: Signal, chat_id: str, token: str) -> None:
    emoji = _DIRECTION_EMOJI[signal.direction]
    lines = [
        f"{emoji} *{signal.direction.value} — {signal.symbol}*",
        f"Confidence: {signal.confidence:.0%}",
        "",
        "*Reasons:*",
        *[f"• {r}" for r in signal.reasons],
    ]

    lines += _format_sentiment(signal)
    lines += _format_market_context(signal)

    if signal.explanation:
        lines += ["", "*AI Analysis:*", signal.explanation]

    async with Bot(token=token) as bot:
        await bot.send_message(
            chat_id=chat_id,
            text="\n".join(lines),
            parse_mode=ParseMode.MARKDOWN,
        )


async def send_alert(alert: Alert, chat_id: str, token: str) -> None:
    emoji = _ALERT_EMOJI.get(alert.alert_type, "⚠️")
    text = f"{emoji} *Alert — {alert.symbol}*\n{alert.message}"

    async with Bot(token=token) as bot:
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode=ParseMode.MARKDOWN,
        )
