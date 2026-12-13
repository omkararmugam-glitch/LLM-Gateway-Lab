import asyncio
import secrets
from pathlib import Path

if not Path(".env").exists():
    Path(".env").write_text(
        Path(".env.example")
        .read_text()
        .replace("GATEWAY_KEY=", "GATEWAY_KEY=" + secrets.token_urlsafe(32))
    )
for directory in [
    "models",
    "data/raw",
    "data/processed",
    "data/splits",
    "data/cache_pairs",
    "artifacts/real",
    "notebooks",
    "docs",
    "tests/unit",
    "tests/integration",
    "tests/security",
]:
    Path(directory).mkdir(parents=True, exist_ok=True)
from app.database.connection import Store  # noqa: E402


async def init():
    db = Store()
    await db.init()
    await db.engine.dispose()


asyncio.run(init())
