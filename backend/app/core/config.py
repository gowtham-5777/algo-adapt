from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    database_url: SecretStr = SecretStr("sqlite:///./algoadapt.db")
    database_url_unpooled: SecretStr = SecretStr("")
    llm_provider: Literal["groq"] = "groq"
    llm_model: Literal["openai/gpt-oss-120b"] = "openai/gpt-oss-120b"
    groq_api_key: SecretStr = SecretStr("")
    jwt_secret: SecretStr = SecretStr("")
    frontend_origins: str = ""


settings = Settings()
