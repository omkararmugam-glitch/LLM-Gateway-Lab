from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import cfg


class Store:
    def __init__(self, url=None):
        self.engine = create_async_engine(url or cfg.database_url)

    async def init(self):
        async with self.engine.begin() as db:
            for sql in [
                "PRAGMA journal_mode=WAL",
                "CREATE TABLE IF NOT EXISTS ledger(owner TEXT,day TEXT,tokens INTEGER,cost REAL,PRIMARY KEY(owner,day))",
                "CREATE TABLE IF NOT EXISTS cache(id TEXT PRIMARY KEY,scope TEXT,owner TEXT,prompt TEXT,payload TEXT,expires REAL,used REAL)",
                "CREATE INDEX IF NOT EXISTS scope_idx ON cache(scope)",
                "CREATE INDEX IF NOT EXISTS cache_recency ON cache(owner, used)",
            ]:
                await db.execute(text(sql))
