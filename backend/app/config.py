from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.services.prices import AUDIO_PRICES_PER_MINUTE, TOKEN_PRICES

# It was in the public README, so anyone could sign tokens with it.
PUBLIC_JWT_SECRET = "only-for-the-free-demo-on-this-computer"
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # hide_input_in_errors keeps secrets out of the startup error when a value is missing.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_ignore_empty=True, extra="ignore", hide_input_in_errors=True
    )

    openai_api_key: SecretStr = Field(min_length=1)
    openai_model: str = "gpt-6-luna"
    openai_reasoning_effort: str = "low"
    openai_transcribe_model: str = "gpt-transcribe"
    # Free scripted answers instead of OpenAI, for testing by hand.
    mock_ai: bool = False
    # For all users together. A new day starts at midnight UTC.
    daily_spend_limit_usd: Decimal = Field(default=Decimal("2.00"), ge=0)
    # The part of the daily limit that only visitors of the demo can use.
    demo_reserved_usd: Decimal = Field(default=Decimal("1.00"), ge=0)
    # Sample people agree, answer and say yes by themselves. Off lets a person play their part.
    sample_people_answer: bool = True
    database_url: SecretStr = Field(min_length=1)
    frontend_urls: str = Field(min_length=1)
    # At least 32 characters, because a short secret can be guessed from any token.
    jwt_secret: SecretStr = Field(min_length=32)
    # Only for local development without HTTPS.
    cookie_secure: bool = True
    vercel: bool = False

    @model_validator(mode="after")
    def forbid_public_secret(self) -> "Settings":
        if self.jwt_secret.get_secret_value() == PUBLIC_JWT_SECRET:
            raise ValueError("JWT_SECRET is public, so choose a random one")
        return self

    @model_validator(mode="after")
    def require_secure_cookie_online(self) -> "Settings":
        if self.vercel and not self.cookie_secure:
            raise ValueError("COOKIE_SECURE cannot be off on Vercel")
        return self

    @model_validator(mode="after")
    def forbid_mock_ai_online(self) -> "Settings":
        if self.vercel and self.mock_ai:
            raise ValueError("MOCK_AI cannot be on on Vercel")
        return self

    @model_validator(mode="after")
    def require_known_prices(self) -> "Settings":
        """Without a price, the daily limit could not work."""
        if self.openai_model not in TOKEN_PRICES:
            raise ValueError("OPENAI_MODEL has no price in app/services/prices.py")
        if self.openai_transcribe_model not in AUDIO_PRICES_PER_MINUTE:
            raise ValueError("OPENAI_TRANSCRIBE_MODEL has no price in app/services/prices.py")
        return self

    @property
    def account_spend_limit_usd(self) -> Decimal:
        """What is left for accounts. With a low limit, the demo never takes more than half."""
        reserved = min(self.demo_reserved_usd, self.daily_spend_limit_usd / 2)
        return self.daily_spend_limit_usd - reserved

    @property
    def allowed_origins(self) -> list[str]:
        return [url.strip().rstrip("/") for url in self.frontend_urls.split(",") if url.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
