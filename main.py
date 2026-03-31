import asyncio
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import settings
from data.binance_client import BinanceClient
from scheduler.jobs import analyze_symbol

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _interval_minutes(interval: str) -> int:
    unit = interval[-1]
    value = int(interval[:-1])
    if unit == "m":
        return value
    if unit == "h":
        return value * 60
    if unit == "d":
        return value * 1440
    raise ValueError(f"Unsupported interval format: {interval}")


async def main() -> None:
    client = BinanceClient(settings.binance_api_key, settings.binance_api_secret)
    await client.connect()
    logger.info("Connected to Binance")

    scheduler = AsyncIOScheduler()
    minutes = _interval_minutes(settings.interval)

    for symbol in settings.symbol_list:
        scheduler.add_job(
            analyze_symbol,
            trigger="interval",
            minutes=minutes,
            args=[symbol, client, settings],
            id=f"analyze_{symbol}",
            max_instances=1,
            next_run_time=datetime.now(timezone.utc),  # run immediately on startup
        )

    scheduler.start()
    logger.info(
        "Scheduler running — monitoring %s every %s",
        ", ".join(settings.symbol_list),
        settings.interval,
    )

    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        scheduler.shutdown(wait=False)
        await client.disconnect()
        logger.info("Shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())
