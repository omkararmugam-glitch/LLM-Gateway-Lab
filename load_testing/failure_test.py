import asyncio

from app.config import cfg
from app.main import app
from evaluation.statistics import save

from .async_load_test import body, endpoint, server


async def failures():
    rows = []
    async with server() as c:
        g = app.state.g
        m = g.manager
        cfg.timeout = 0.15
        cfg.cooldown = 0.2
        cfg.trip = 1

        async def probe(name, tier="cheap", fault=None, expected=200):
            if fault:
                m.provider.faults[tier] = [fault]
            r = await c.post(endpoint, json=body(name, "always_" + tier, False))
            p = r.json().get("gateway", {})
            rows.append(
                dict(
                    scenario=name,
                    router="always_" + tier,
                    status=r.status_code,
                    model=p.get("model"),
                    fallback=p.get("fallback"),
                    state=m.circuits[tier].state,
                    errors=str(p.get("errors")),
                )
            )
            assert r.status_code == expected, (name, r.text)
            return p

        assert (await probe("cheap unavailable", fault="unavailable"))["fallback"]
        assert (await probe("open"))["fallback"]
        await asyncio.sleep(0.21)
        assert not (await probe("recovery"))["fallback"]
        assert (await probe("strong unavailable", "strong", "unavailable"))["fallback"]
        await asyncio.sleep(0.21)
        cfg.trip = 3
        assert len((await probe("timeout", fault="timeout"))["calls"]) == 2
        assert len((await probe("temporary limit", fault="429"))["calls"]) == 2
        cfg.daily_tokens = 1
        await probe("budget", expected=402)
        cfg.daily_tokens = 100000
        cfg.concurrency = 1
        cfg.queue = 0
        g.slots = asyncio.Semaphore(1)
        m.provider.faults["cheap"] = ["timeout"]
        first = asyncio.create_task(probe("busy"))
        while not g.active:
            if first.done():
                raise RuntimeError("busy probe finished early")
            await asyncio.sleep(0.001)
        await probe("saturation", expected=503)
        await first
        cfg.queue = 16
        start = m.counts["calls"]
        results = await asyncio.gather(
            *(c.post(endpoint, json=body("duplicate")) for _ in range(8))
        )
        assert all(r.is_success for r in results) and m.counts["calls"] - start == 1
        rows.append(dict(scenario="8 duplicates, 1 call", status=200, router="rule_based"))
    return save(
        "failures",
        rows,
        [r["scenario"] for r in rows],
        "Injected mock faults, transient test limits.",
        n=len(rows),
    )


if __name__ == "__main__":
    print(asyncio.run(failures()))
