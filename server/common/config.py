from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5-20251001"

    tools_api_host: str = "127.0.0.1"
    tools_api_port: int = 8001
    tools_api_db_path: str = "server/tools_api/seed_data.sqlite"

    @property
    def tools_api_url(self) -> str:
        return f"http://{self.tools_api_host}:{self.tools_api_port}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
