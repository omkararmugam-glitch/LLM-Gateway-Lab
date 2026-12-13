import hashlib
import json
from pathlib import Path

import yaml
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    gateway_key: SecretStr = SecretStr("")
    user_keys: dict[str, SecretStr] = {}
    backend_mode: str = "mock"
    allow_real_api_calls: bool = False
    random_seed: int = 42
    enable_exact_cache: bool = True
    enable_semantic_cache: bool = True
    default_router: str = "rule_based"
    database_url: str = "sqlite+aiosqlite:///./gateway.db"
    rpm: int = Field(120, ge=1)
    daily_tokens: int = Field(200000, ge=0)
    daily_usd: float = 2
    reset_hour_utc: int = Field(0, ge=0, le=23)
    concurrency: int = Field(16, ge=1)
    queue: int = Field(128, ge=0)
    timeout: float = 3
    retries: int = Field(1, ge=0)
    cooldown: float = 10
    trip: int = Field(3, ge=1)


cfg = Settings()


def read(name):
    return yaml.safe_load(Path(f"configs/{name}.yaml").read_text())


mock, prices, rules, policy, experiment = map(
    read, ["mock_models", "pricing", "routing", "cache", "evaluation"]
)


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


out = Path("artifacts/simulated")
out.mkdir(exist_ok=True, parents=True)
