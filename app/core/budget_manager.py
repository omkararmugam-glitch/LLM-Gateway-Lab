from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import text

from app.config import cfg
from app.services.cost_calculator import cost


def day():
    return str((datetime.now(UTC) - timedelta(hours=cfg.reset_hour_utc)).date())


class Budget:
    def __init__(self, store):
        self.store = store

    async def change(self, u, d, n, c):
        async with self.store.engine.begin() as db:
            args = dict(u=u, d=d, n=n, c=c, cap=cfg.daily_tokens, limit=cfg.daily_usd)
            await db.execute(text("INSERT OR IGNORE INTO ledger VALUES(:u,:d,0,0)"), args)
            result = await db.execute(
                text("""UPDATE ledger SET tokens=tokens+:n,cost=cost+:c
   WHERE owner=:u AND day=:d AND ( (:n<=0 AND :c<=0) OR
   (tokens+:n<=:cap AND cost+:c<=:limit))"""),
                args,
            )
            if not result.rowcount:
                raise HTTPException(402, "daily budget exceeded")

    async def reserve(self, user, q, tier):
        entry = (user, day(), q.tokens + q.max_tokens, cost(tier, q.tokens, q.max_tokens))
        await self.change(*entry)
        return entry

    async def usage(self, user):
        async with self.store.engine.connect() as db:
            n, c = (
                await db.execute(
                    text("SELECT tokens,cost FROM ledger WHERE owner=:u AND day=:d"),
                    dict(u=user, d=day()),
                )
            ).first() or (0, 0)
        return dict(
            tokens=n, cost=c, remaining_tokens=cfg.daily_tokens - n, remaining_usd=cfg.daily_usd - c
        )
