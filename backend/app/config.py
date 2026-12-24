from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # hide_input_in_errors keeps secrets out of the startup error when a value is missing.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True)

    openai_api_key: SecretStr = Field(min_length=1)
    openai_model: str = Field(min_length=1)
    # Empty means the model's own default, because models accept different values.
    openai_reasoning_effort: str = ""
    database_url: SecretStr = Field(min_length=1)
    frontend_urls: str = Field(min_length=1)
    vercel: bool = False

    @property
    def allowed_origins(self) -> list[str]:
        return [url.strip().rstrip("/") for url in self.frontend_urls.split(",") if url.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
