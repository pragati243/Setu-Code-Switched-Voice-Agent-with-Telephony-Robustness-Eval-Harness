from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-haiku-4-5-20251001"

    tools_api_host: str = "127.0.0.1"
    tools_api_port: int = 8001
    tools_api_db_path: str = "server/tools_api/seed_data.sqlite"

    gateway_host: str = "127.0.0.1"
    gateway_port: int = 8000

    whisper_model_size: str = "small"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"

    tts_voice: str = "hi-IN-SwaraNeural"

    vad_sample_rate: int = 16000
    vad_frame_ms: int = 30
    vad_aggressiveness: int = 2
    vad_start_trigger_frames: int = 3
    vad_end_silence_ms: int = 600

    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_db: str = "setu"
    postgres_user: str = "setu"
    postgres_password: str = "setu"

    @property
    def tools_api_url(self) -> str:
        return f"http://{self.tools_api_host}:{self.tools_api_port}"

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
