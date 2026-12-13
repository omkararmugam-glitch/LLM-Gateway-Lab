# LLM Gateway Lab

**When is a second model call worth the cost?** Run a local FastAPI gateway that chooses between two model tiers, reuses cached answers, and tracks the cost of every attempt. Compare five routing strategies on the same requests.

[Quick start](#quick-start) · [Try the gateway](#try-the-gateway) · [Results](#routing-results) · [Architecture](#architecture) · [API](#api) · [Experiment report](docs/experiment_report.md)

> **Offline simulation** · Python 3.12 · CPU only · No provider key or GPU required  
> The gateway uses seeded mock providers. Known tasks produce checkable answers. Free-form prompts return labelled echoes so you can inspect routing, streaming, and billing decisions without spending API credits.

## Routing results

The cheap-first cascade passed **75 of 84 checks**, one fewer than always using the strong model. It called the strong model on 16 of 96 requests and spent **74.3% less in simulated inference costs**, including both calls when it escalated.

![Simulated quality against cost per request for five routers. Cascade and learned routing cost nearly the same, but cascade passes more checks.](artifacts/simulated/pareto.png)

| Strategy | Checks passed | Quality | Simulated cost per 1,000 requests¹ | Mean latency |
|---|---:|---:|---:|---:|
| Always cheap | 64 / 84 | 76.2% | $0.0103 | 23.01 ms |
| Always strong | 76 / 84 | 90.5% | $0.1566 | 53.85 ms |
| Rule-based | 73 / 84 | 86.9% | $0.1267 | 46.28 ms |
| Learned | 69 / 84 | 82.1% | $0.0388 | 28.57 ms |
| **Cheap-first cascade** | **75 / 84** | **89.3%** | **$0.0402** | **31.59 ms** |

¹ Mean cost multiplied by 1,000 for readability. Each strategy handled the same **96 held-out requests** with caching disabled. Cost and local inference latency include all 96. Quality excludes 12 programming tasks because the lab has no verified sandbox for running generated code.

**How close was the result?** The cascade’s paired 95% bootstrap interval for the quality difference from always strong was **−4.76 to +2.38 percentage points**. It narrowly cleared the predefined −5 point margin. Only seven scored template families contributed, so the result is sensitive to the workload. Real provider quality, prices, and latency remain untested.

[Full results and confidence intervals](docs/experiment_report.md) · [Routing data](artifacts/simulated/routing.json) · [Evaluation design](docs/evaluation_methodology.md)

## Quick start

Use **Windows PowerShell** in the repository root with Python 3.12 on your path. The first setup needs access to Python packages. The default gateway and experiments run offline after installation.

**Terminal 1** · Set up the project once, then start the gateway.

~~~powershell
.\scripts\setup.ps1
.\scripts\start_gateway.ps1
~~~

Setup creates a project-local virtual environment, generates a private gateway key in `.env` on a fresh checkout, initializes SQLite, registers the Jupyter kernel, verifies the dataset, and trains the router. On later runs, use just the start script.

Open [Swagger UI](http://127.0.0.1:8000/docs) or check [readiness](http://127.0.0.1:8000/ready). Swagger assets are served locally.

**Terminal 2** · Connect the CLI to the running gateway.

~~~powershell
.\.venv\Scripts\Activate.ps1
python -m cli.main status
python -m cli.main chat --router learned
~~~

The CLI reads your local key automatically. If activation is unavailable, use `.\.venv\Scripts\python.exe` in place of `python`.

### Docker option

After setup, you can run the backend in Docker instead of starting the local Uvicorn process. Both use port 8000. Compose reads the gateway key from `.env` and binds the published port to localhost.

~~~powershell
docker compose up --build
~~~

The image trains its own router. Removing the container also removes its SQLite data unless you configure persistent storage.

## Try the gateway

At the `You >` prompt, enter these lines one at a time. Start with a fresh cache.

~~~text
What is machine learning?
/reset
What is machine learning?
/reset
What is machine learning
/reset
/router cascade
Return only a valid JSON array containing five programming languages.
/usage
/exit
~~~

| What to watch | What happens |
|---|---|
| First request | The learned router compares its prediction with a validation-selected cutoff. Inspect `confidence`, `reason`, and `model`. |
| Exact repeat | `/reset` clears conversation history and keeps the cache. An exact hit has an empty `calls` list, zero current cost, and the original generation cost in `original_cost`. |
| Missing question mark | With the included TF-IDF threshold, the gateway can reuse the first answer. Inspect `similarity` and `cache`. |
| JSON request | The cheap echo fails JSON validation. The cascade calls both models and charges both attempts. The strong echo can still fail the requested format. |

Use `/stream` to toggle Server-Sent Events, `/cache` to bypass caching, and `/help` to see the remaining controls. The cascade checks the buffered cheap response before sending any text.

### A correct match can still return a wrong answer

The [cache replay](artifacts/simulated/cache_test.json) returned **26 hits across 88 pairs** at a validation-selected threshold of 0.70. All 26 matched equivalent prompts, yet **4 returned answers were wrong** because their source entries were deliberately labelled incorrect. Matching precision reached 100% on this sample while recall was 65% and the wrong-answer rate among hits was 15.4%.

The [cache implementation](app/cache/cache_manager.py) scopes entries by user, conversation, routing policy, and generation settings. It checks exact keys before comparing eligible prompts with cosine similarity. Guards preserve changes to numbers, names, and negation. TF-IDF runs locally by default. [Optional CPU embeddings and cache limitations](docs/semantic_cache.md) are documented separately.

## Architecture

~~~mermaid
flowchart TD
    A[CLI or API client] --> B[FastAPI authentication and validation]
    B --> C[Rate limit and bounded queue]
    C --> D{Exact or semantic hit?}
    D -->|Yes| J[JSON or SSE response]
    D -->|No or disabled| E[Routing policy]
    E --> F[Circuit breaker and budget reservation]
    F --> G[Cheap or strong provider]
    G --> H[Reconcile usage and check output]
    H -->|Cascade escalation| F
    H -->|Final answer| J
    H -->|Eligible JSON| I[Cache storage]
    J -->|Completed eligible stream| I
    J --> K[Structured logs and Prometheus]
~~~

**Routing.** `always_cheap` and `always_strong` establish the baselines. `rule_based` scores observable signals such as conversation length, math, and programming terms. `learned` uses calibrated logistic regression to estimate whether the cheap response will pass. `cascade` inspects an actual cheap response for visible failures before deciding whether to escalate. [Compare the policies](docs/routing_strategies.md).

**Reliability.** The gateway reserves tokens and estimated cost before each provider attempt, then reconciles usage in SQLite. Timeouts, bounded retries, per-provider circuit breakers, and fallback handle transient failures. The [failure suite](load_testing/failure_test.py) also exercises queue saturation, exhausted budgets, and eight concurrent duplicates sharing a single inference call.

**Local boundaries.** Use a single worker. Rate windows, circuit state, and duplicate suppression live in process memory. SQLite stores cached content in plaintext. Keep secrets out of prompts and use `cache=false` for sensitive requests. The interactive gateway only accepts mock mode. The [separate provider adapter](app/providers/openai_compatible.py) is disabled by default. [Security and budgets](docs/security.md) · [Limitations](docs/limitations.md)

## API

In Swagger, select **Authorize** and enter the private `GATEWAY_KEY` value from `.env`. For a direct request, run the following from the repository root while the gateway is running.

~~~powershell
$key = (Get-Content .env | Where-Object { $_ -like 'GATEWAY_KEY=*' }) -replace '^GATEWAY_KEY=', ''
$body = @{
    messages = @(@{ role = 'user'; content = 'Define binary search' })
    router = 'learned'
    cache = $true
} | ConvertTo-Json -Depth 5

$response = Invoke-RestMethod -Method Post `
    -Uri 'http://127.0.0.1:8000/v1/chat/completions' `
    -Headers @{ Authorization = "Bearer $key" } `
    -ContentType 'application/json' -Body $body

$response.gateway | Format-List
~~~

| Endpoint | Access | Purpose |
|---|---|---|
| `POST /v1/chat/completions` | Bearer | Text messages, routing, cache controls, JSON responses, or SSE |
| `GET /v1/models` | Bearer | Available mock models |
| `GET /v1/usage` | Bearer | Caller’s spend, remaining budget, and cache statistics |
| `GET /v1/status` | Bearer | Caller activity plus backend and breaker details for admins |
| `DELETE /v1/cache` | Bearer | Clear the caller’s cache |
| `GET /metrics` | Admin | Prometheus metrics |
| `GET /health`, `GET /ready` | Public | Liveness and readiness |

The [request schema](app/schemas/request.py) supports a subset of OpenAI-style chat completions. A fixed mock model overrides the router. Tools, multimodal input, and multiple completions are unsupported. SSE sends content deltas, final gateway metadata, and `[DONE]`.

## Reproduce the experiments

The [dataset](data/splits) contains **480 synthetic conversations** across eight categories. Related template families stay together in the 288 / 96 / 96 train, validation, and test split. The training pipeline learns from checked cheap-model responses and selects its threshold on validation data. A SHA-256 check guards the held-out file.

From an activated terminal, run the full workflow with `.\scripts\run_evaluation.ps1` or pick individual commands below. Re-running experiments replaces their corresponding artifacts. Restart the interactive gateway to load a newly trained router or cache threshold.

~~~powershell
python -m cli.main train-router
python -m cli.main evaluate-routers
python -m cli.main evaluate-cache
python -m cli.main benchmark --count 100
python -m cli.main test-failures
python -m cli.main generate-report
python -m cli.main summary
~~~

The benchmark starts a separate loopback server. The [recorded load run](artifacts/simulated/load.csv) completed 2,000 measured requests across concurrency levels 1, 10, 50, and 100 with zero HTTP errors. Its client and simulated providers share a process. The separate [streaming results](artifacts/simulated/stream.csv) include cancellation and follow-up cache checks.

### Tests and notebooks

~~~powershell
.\scripts\run_tests.ps1
python -m scripts.notebooks
~~~

The test script runs secret scanning, Ruff, dataset integrity checks, and pytest. The notebook runner executes all eight notebooks in memory. To explore them interactively, select the **LLM Gateway Lab** kernel in VS Code. [GitHub Actions](.github/workflows/ci.yml) defines the automated checks.

## Explore the repository

| Start here | What you’ll find |
|---|---|
| [Gateway service](app/services/gateway_service.py) · [API](app/main.py) | FastAPI, asyncio, SQLAlchemy, SQLite, and Prometheus |
| [Router training](evaluation/train_router.py) · [Statistics](evaluation/statistics.py) | Scikit-learn, Joblib, NumPy, pandas, SciPy, Wilson intervals, and paired bootstrap |
| [CLI](cli/main.py) · [Demo script](docs/demo_script.md) | Typer and Rich commands for live requests and experiments |
| [Notebooks](notebooks) · [Charts and data](artifacts/simulated) | Exploratory analysis, calibration, cost, quality, and latency plots |
| [Configuration](configs) · [Windows package snapshot](requirements-windows.lock) | Mock capabilities, pricing, cache thresholds, and dependency versions |
| [Architecture notes](docs/architecture.md) · [Tests](tests) | Request lifecycle, failure handling, and regression coverage |

**Ideas for contributors** · Add independent prompt families, evaluate cache matching with multiple competing candidates, or benchmark mixed traffic under contention. Include the workload, seed, sample size, and limitations with any performance claim. Keep credentials, private prompts, and local databases out of contributions.
