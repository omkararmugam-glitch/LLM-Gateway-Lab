# Local trust boundary

Setup creates a random bearer key in .env. Keep it private and restrict access to the project directory. This workspace sits under OneDrive. Git ignores do not prevent cloud sync. Keep sensitive data outside synchronized directories. USER_KEYS can supply a JSON object mapping additional user names to independent high-entropy keys of at least 24 characters. The generated key identifies admin. Keys are hashed with SHA-256 and compared in constant time. SQLite stores no raw bearer keys.

The default sliding window allows 120 requests per minute per user. DAILY_TOKENS defaults to 200000, DAILY_USD to 2 synthetic dollars and RESET_HOUR_UTC to 0. Every attempt reserves prompt tokens plus max_tokens using a conditional SQLite update within a transaction. Reconciliation releases unused amounts against the original day, including across midnight. Mock failures report zero usage. Cancellation during generation releases mock reservations. A crash can leave a conservative over-reservation until reset.

Logs allow only request identifiers, decision fields, counts, cost, latency and error categories. The ordinary cache database contains plaintext. Do not submit secrets. Metrics require admin. Keep the server local. There is no prompt-injection defense. Only load trusted local Joblib files. Never evaluate generated code on the host.

## Future real evaluation

No live command is exposed. The interactive gateway refuses non-mock mode. The separate evaluation module requires explicit authorization after MCP Agent Lab, real mode, the allow flag, HTTPS credentials, two model names and positive request, token and USD limits. Keep credentials server-side. The real section of pricing.yaml requires version, source, ISO effective_date, cheap and strong input/output USD per million pairs, and context_tokens bounds keyed by tier. Leave it empty during offline work.

A file lock serializes attempts. Before sending, checkpoint the full provider context bound at the higher token rate. Reconcile completed attempts from reported usage and optional billed_cost_usd. Uncertain attempts retain reservations. A 429 stops the run and records Retry-After. Resume only after the provider window and within authorized limits. Matching checkpoint entries reuse prior responses. Checkpoints hold plaintext under ignored artifacts/real. A full balanced 96-prompt comparison needs up to 192 successful calls before retries. No replay timing or real training claim is made. Accurate ceilings depend on correct context bounds, prices and provider accounting.
