# Request lifecycle

Run one Uvicorn worker on loopback. FastAPI lifespan creates the SQLite schema, cache, router, concurrency semaphore and per-tier breakers. Pydantic rejects unknown request fields. Even an exact hit requires a valid caller, admission and a rate-limit slot.

The gateway bounds active inference and waiting work. A fixed array of async locks serializes identical cacheable requests through lookup and normal JSON storage. Hash collisions can serialize unrelated requests. SSE releases the inference slot before sending buffered chunks. Concurrent streams can therefore repeat generation. Disconnecting during delivery leaves already generated usage charged.

A backend must pass its circuit gate before a ledger reservation. Transient failures retry with bounded exponential jitter and a fresh reservation. Invalid or unavailable responses skip retries. Fallback attempts the opposite tier. A rejected cascade answer cannot be reused as fallback. Both attempts contribute to usage. When both tiers fail the gateway returns 503.

Closed circuits count failures. Open circuits skip calls during cooldown. Half-open admits one probe. A successful probe resets the count. These states and sliding rate windows are process-local. Daily balances survive restart.

There are three timing scopes. Router evaluation measures local inference including checker time. Gateway metadata adds admission wait, ledger and cache overhead through response preparation. Loopback benchmarks include HTTP transport and client scheduling. The SSE test additionally measures time to first chunk, chunk spacing and completion.
