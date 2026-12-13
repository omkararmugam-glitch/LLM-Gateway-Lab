"""Dedicated process entry point. Never targets a configured remote host."""

import asyncio
import logging
import secrets
import socket
import tempfile
import time
from contextlib import asynccontextmanager

import httpx
import numpy as np
import psutil
import uvicorn
from pydantic import SecretStr

from app.config import cfg
from app.main import app
from evaluation.statistics import save

from .streaming_test import streams

endpoint = "/v1/chat/completions"


@asynccontextmanager
async def server():
    if cfg.backend_mode != "mock":
        raise RuntimeError("Mock required")
    old = cfg.model_copy()
    key = secrets.token_urlsafe()
    logger = logging.getLogger("lab")
    previous = logger.disabled
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock:
        cfg.gateway_key = SecretStr(key)
        cfg.database_url = f"sqlite+aiosqlite:///{tmp}/bench.db"
        cfg.daily_tokens = 10**9
        cfg.daily_usd = 1000
        cfg.rpm = 100000
        logger.disabled = True
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        service = uvicorn.Server(
            uvicorn.Config(app, log_level="error", access_log=False, log_config=None)
        )
        task = asyncio.create_task(service.serve(sockets=[sock]))
        try:
            while not service.started:
                if task.done():
                    raise RuntimeError("Uvicorn failed")
                await asyncio.sleep(0.02)
            async with httpx.AsyncClient(
                base_url=f"http://127.0.0.1:{port}",
                trust_env=False,
                timeout=60,
                headers={"Authorization": "Bearer " + key},
            ) as client:
                yield client
        finally:
            service.should_exit = True
            await task
            logger.disabled = previous
            for k in type(cfg).model_fields:
                setattr(cfg, k, getattr(old, k))


def body(prompt, router="rule_based", cache=True, semantic=True):
    return dict(
        messages=[dict(role="user", content=prompt)], router=router, cache=cache, semantic=semantic
    )


async def run(client, level, mode, strategy, count, duration, warmup):
    await client.delete("/v1/cache")
    prompt = "Explain how a database index accelerates repeated queries on a large table"

    async def send(i, prime=False):
        s = prompt if mode in ("warm", "semantic") else f"{prompt} {i}"
        if mode == "semantic" and not prime:
            s += "?"
        start = time.perf_counter()
        try:
            r = await client.post(
                endpoint, json=body(s, strategy, mode != "off", mode == "semantic")
            )
            p = r.json().get("gateway", {})
            code = r.status_code
        except httpx.HTTPError:
            p = {}
            code = 0
        return (time.perf_counter() - start) * 1000, code, p

    end = time.perf_counter() + warmup
    while time.perf_counter() < end:
        await send(-1, True)
    if mode in ("warm", "semantic"):
        await send(0, True)
    proc = psutil.Process()
    proc.cpu_percent()
    rows = []
    start = time.perf_counter()
    while len(rows) < count if not duration else time.perf_counter() - start < duration:
        size = level if duration else min(level, count - len(rows))
        rows.extend(await asyncio.gather(*(send(len(rows) + i) for i in range(size))))
    elapsed = time.perf_counter() - start
    n = len(rows)
    good = [p for _, code, p in rows if code == 200]
    p50, p95, p99 = np.percentile([r[0] for r in rows], [50, 95, 99])
    return dict(
        router=strategy,
        concurrency=level,
        mode=mode,
        n=n,
        rps=n / elapsed,
        success_rps=len(good) / elapsed,
        p50=p50,
        p95=p95,
        p99=p99,
        error_rate=1 - len(good) / n,
        http429=sum(r[1] == 429 for r in rows),
        queue_ms=np.mean([p["queue_ms"] for p in good]) if good else None,
        hit_rate=sum(p["cache"] in ("semantic", "exact") for p in good) / n,
        cpu_percent=proc.cpu_percent(),
        rss_mb=proc.memory_info().rss / 2**20,
        mock_ms=sum(p["mock_delay_ms"] for p in good) / n,
    )


async def benchmark(count=100, duration=0, warmup=0):
    if count < 1 or duration < 0:
        raise ValueError("Invalid workload")
    rows = []
    async with server() as client:
        for level in [1, 10, 50, 100]:
            for mode, strategy in [
                ("off", "always_cheap"),
                ("off", "always_strong"),
                ("cold", "rule_based"),
                ("warm", "rule_based"),
                ("semantic", "rule_based"),
            ]:
                row = await run(client, level, mode, strategy, count, duration, warmup)
                print("Simulated", level, mode, row["error_rate"], flush=True)
                rows.append(row)
        await streams(client)
    return save(
        "load",
        rows,
        ["index explanation", count, duration, warmup],
        "Local Uvicorn and client share one process. Burst batches, elevated mock quotas. RSS sampled at end.",
        n=sum(r["n"] for r in rows),
        count=count,
        duration=duration,
        warmup=warmup,
    )


if __name__ == "__main__":
    asyncio.run(benchmark())
