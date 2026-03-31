import anthropic

from data.models import OHLCV, Signal

_client: anthropic.AsyncAnthropic | None = None


def _get_client(api_key: str) -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=api_key)
    return _client


async def explain_signal(signal: Signal, candles: list[OHLCV], api_key: str) -> str:
    client = _get_client(api_key)
    latest = candles[-1]
    period_change = ((latest.close - candles[0].close) / candles[0].close) * 100

    prompt = f"""You are a crypto market analyst. Explain the following trading signal concisely for an investor.

Symbol: {signal.symbol}
Signal: {signal.direction.value} (confidence: {signal.confidence:.0%})
Current price: ${latest.close:,.2f}
Period change: {period_change:+.2f}%
Technical reasons:
{chr(10).join(f"- {r}" for r in signal.reasons)}

Write 2-3 sentences explaining what this signal means and why the indicators point in this direction. Be direct and avoid jargon."""

    message = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text
