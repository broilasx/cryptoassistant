from datetime import datetime

from binance import AsyncClient

from data.models import OHLCV


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._client: AsyncClient | None = None

    async def connect(self) -> None:
        self._client = await AsyncClient.create(self._api_key, self._api_secret)

    async def disconnect(self) -> None:
        if self._client:
            await self._client.close_connection()

    async def get_ohlcv(self, symbol: str, interval: str, limit: int = 100) -> list[OHLCV]:
        assert self._client, "Call connect() first"
        klines = await self._client.get_klines(symbol=symbol, interval=interval, limit=limit)
        return [
            OHLCV(
                symbol=symbol,
                timestamp=datetime.fromtimestamp(k[0] / 1000),
                open=float(k[1]),
                high=float(k[2]),
                low=float(k[3]),
                close=float(k[4]),
                volume=float(k[5]),
            )
            for k in klines
        ]

    async def get_ticker_24h(self, symbol: str) -> dict:
        assert self._client, "Call connect() first"
        return await self._client.get_ticker(symbol=symbol)
