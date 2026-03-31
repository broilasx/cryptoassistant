import logging

import aiohttp
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from data.models import SentimentData

logger = logging.getLogger(__name__)

_analyzer = SentimentIntensityAnalyzer()

_SYMBOL_SUBREDDITS: dict[str, list[str]] = {
    "BTC": ["Bitcoin", "CryptoCurrency"],
    "ETH": ["ethereum", "CryptoCurrency"],
    "DEFAULT": ["CryptoCurrency"],
}

_HEADERS = {"User-Agent": "cryptoassistant/1.0 (market analysis bot)"}


def _base_symbol(symbol: str) -> str:
    for base in ("USDT", "USDC", "BTC", "ETH", "BNB"):
        if symbol.endswith(base):
            return symbol[: -len(base)]
    return symbol


async def _fetch_reddit_sentiment(session: aiohttp.ClientSession, symbol: str) -> tuple[float, int]:
    base = _base_symbol(symbol)
    subreddits = _SYMBOL_SUBREDDITS.get(base, _SYMBOL_SUBREDDITS["DEFAULT"])

    scores: list[float] = []
    for sub in subreddits:
        try:
            url = f"https://www.reddit.com/r/{sub}/hot.json?limit=25"
            async with session.get(url, headers=_HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json()
                posts = data.get("data", {}).get("children", [])
                for post in posts:
                    title = post.get("data", {}).get("title", "")
                    if base.upper() in title.upper() or symbol.upper() in title.upper() or sub.lower() == "bitcoin" or sub.lower() == "ethereum":
                        score = _analyzer.polarity_scores(title)["compound"]
                        scores.append(score)
        except Exception:
            logger.debug("Reddit fetch failed for r/%s", sub)

    if not scores:
        return 0.0, 0
    return round(sum(scores) / len(scores), 3), len(scores)


async def _fetch_fear_greed(session: aiohttp.ClientSession) -> tuple[int, str]:
    try:
        url = "https://api.alternative.me/fng/?limit=1"
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status != 200:
                return None, None
            data = await resp.json()
            entry = data["data"][0]
            return int(entry["value"]), entry["value_classification"]
    except Exception:
        logger.debug("Fear & Greed fetch failed")
        return None, None


async def fetch_sentiment(symbol: str) -> SentimentData:
    async with aiohttp.ClientSession() as session:
        reddit_score, reddit_posts = await _fetch_reddit_sentiment(session, symbol)
        fg_value, fg_label = await _fetch_fear_greed(session)

    return SentimentData(
        reddit_score=reddit_score,
        reddit_posts=reddit_posts,
        fear_greed_value=fg_value,
        fear_greed_label=fg_label,
    )
