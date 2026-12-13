# Interview questions

**Why route?** Paying the higher price for every prompt wastes capacity when a cheaper model succeeds. Sending every prompt to the cheap model risks silent errors. Estimate the trade-off on the same inputs.

**What does the classifier learn?** It estimates the probability that the cheap answer passes a deterministic checker, conditional on observable request features. Training uses checked mock answers. Validation chooses a cutoff with F0.5. The simulation-trained predictor has no guaranteed transfer to a real model.

**How is this different from fine-tuning or retrieval?** Fine-tuning changes model parameters. RAG retrieves supporting material. Routing chooses an existing inference backend. The lab trains only a small selection classifier.

**What prevents leakage?** Hold related operations and conversations together. Hash test data. Keep the fixture map behind the provider. Pass only Chat to feature extraction. The cascade sees request and answer text without reference answers.

**Why can cosine similarity fail?** Normalized vector dot products measure alignment. A changed number or negation can leave vectors nearly parallel while reversing the answer. Scope checks and conservative signatures reduce these errors. Maximize validation precision before recall and report incorrect source answers separately.

**How are savings evaluated?** Divide the reduction in average cost by strong average cost. Charge both cascade calls. Inspect paired confidence bounds against a predefined quality margin. Small samples can make apparent wins unstable. A mock quality distribution reflects simulator assumptions.

**What happens during outages?** Bound concurrency, time out attempts, retry transient errors with jitter, then try another eligible tier. An open breaker suppresses traffic until a half-open probe can test recovery. Buffering prevents replacement of already streamed output but increases initial delay.

**How do concurrent budgets work?** Reserve the conservative maximum in a conditional database update before inference. Concurrent writers cannot both spend the final balance. Return the difference afterward. A crash can strand a reservation. Local SQLite is easy to reproduce but limits write parallelism.
