# Five-minute terminal demo

1. Activate .venv in two terminals. Run python -m uvicorn app.main:app --no-access-log in the first.
2. In the second, run python -m cli.main status and identify the simulated mode, breakers, budget and active similarity method.
3. Run python -m cli.main chat and enter “Define binary search” without quotation marks. Use /reset and repeat it. Compare current cost with original_cost. Reset and add a question mark to demonstrate semantic lookup.
4. Use /router cascade and /stream. Enter “Calculate 14 * 8”. The arbitrary prompt produces a labelled echo. Inspect calls, reason and token use, then /exit.
5. Run python -m cli.main summary. Compare the learned and rule-based rows. Open docs/experiment_report.md and inspect paired uncertainty, bad-source hits and the p95 timing at concurrency 100.
6. Run python -m cli.main test-failures for temporary fault injection on an isolated loopback server. Stop the first server with Ctrl+C.
