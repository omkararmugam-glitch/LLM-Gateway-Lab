# Cache scope and evaluation

Exact keys use SHA-256 over the tenant, history including system messages, routing and output controls, model and policy versions, seed and prompt. Transport choice is excluded. SQLite stores plaintext prompts and answers, uses expiration at lookup, and evicts the least recently used entries per owner on insertion. Invalidation is available via DELETE /v1/cache. Change the policy version after behavior changes.

A semantic candidate must share scope and retain the same text after removing limited introductory phrasing and terminal punctuation. This conservative rule preserves changed names, values, order and negation at a cost in recall. CPU embeddings use a local model only. The default fallback uses character TF-IDF fitted to the query and candidates. Cosine is the dot product divided by both vector lengths. Candidate composition can affect TF-IDF scores.

Temperature above 0.2, opt-out, recognized freshness or sensitive terms, provider errors and failed runtime checks prevent storage. These heuristics cannot identify all unsafe requests. Set cache=false for sensitive traffic.

Optional online setup, only when a model download is wanted, uses the following commands. No embedding weights were fetched during offline evaluation.

~~~powershell
python -m pip install -r requirements-embeddings.txt
python -m scripts.embedding
python -m cli.main evaluate-cache
~~~

Restart the server. Status reports the active method. The method-specific validation selection takes precedence over the YAML fallback threshold. Validation maximizes match precision then recall, breaking ties toward the stricter cutoff. The pair experiment compares one candidate at a time, including context changes. Source errors are deliberately labelled on one subject per split. An incorrect answer can come from an invalid match or an equivalent question with an incorrect stored answer. The report separates both. Avoided cost counts bypassed cheap calls, including bad hits. Estimated time savings exclude storage overhead.

## Docker repeat-hit check (simulated, 2026-12-13)

Exact lookup uses the primary key. An owner and recency index finds the newest entry in eviction order. Reusing that entry leaves the order unchanged, so it needs no timestamp write. Accessing an older entry still updates recency. The expiry deadline and budget ledger settings are unchanged. Semantic lookup rechecks the chosen key after scoring.

Two fresh Docker containers ran Uvicorn with loopback HTTP, seed 42, mock learned routing and the prompt "What is machine learning?". After one priming miss, each run alternated 30 exact hits with 30 uncached requests. Measurements use gateway latency in milliseconds, excluding HTTP transfer. Each hit cost zero and made no provider calls.

| Image prefix | Exact mean | Exact median | Cache disabled mean |
|---|---:|---:|---:|
| 79361af92679 | 4.260 | 4.126 | 29.896 |
| ebc32fee397e | 1.130 | 1.076 | 30.050 |

A separate instrumented service run counted 30 cache updates before and zero after for 30 repeat hits. The original manual 112.40 ms mean did not recur under these conditions. The isolated comparison covers a single hot key, with no throughput or mixed-key guarantee. The cause of that earlier outlier remains unresolved.
