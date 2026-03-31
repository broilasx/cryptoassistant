from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    binance_api_key: str
    binance_api_secret: str
    anthropic_api_key: str = ""
    telegram_bot_token: str
    telegram_chat_id: str
    symbols: str = "BTCUSDT,ETHUSDT"
    interval: str = "15m"

    @property
    def symbol_list(self) -> list[str]:
        return [s.strip() for s in self.symbols.split(",")]


settings = Settings()
