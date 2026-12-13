import asyncio
import time

import numpy as np

from evaluation.statistics import save


async def streams(client):
    from .async_load_test import body, endpoint

    rows = []
    for cancel in [False, True]:
        for i in range(3):
            q = body("Discuss storage and throughput. " * 12 + str(i) + str(cancel), "cascade")
            start = time.perf_counter()
            stamps = []
            async with client.stream("POST", endpoint, json=dict(q, stream=True)) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if '"delta": {"content"' in line:
                        stamps.append((time.perf_counter() - start) * 1000)
                        if cancel:
                            break
            total = (time.perf_counter() - start) * 1000
            await asyncio.sleep(0.03)
            hit = (await client.post(endpoint, json=q)).json()["gateway"]["cache"]
            rows.append(
                dict(
                    router="cascade",
                    cancel=cancel,
                    ttft_ms=stamps[0],
                    inter_chunk_ms=np.diff(stamps).mean() if len(stamps) > 1 else None,
                    total_ms=total,
                    next_cache=hit,
                )
            )
    save(
        "stream",
        rows,
        ["storage and throughput"],
        "Buffered simulation. Eight-character chunks approximate token events.",
        n=len(rows),
    )
