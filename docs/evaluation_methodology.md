# Experimental design

Seed 42 assigns five operation families in each of eight categories to three training, one validation and one test family. Each family contains 12 variants covering three difficulty labels. Split sizes are 288, 96 and 96. SHA-256 guards the serialized test file. Training and threshold selection never use held-out outcomes. Difficulty labels control fixture probabilities and do not certify task difficulty.

Models sample repeatable quality, delay and failure streams by conversation, tier and seed. The same conversation sees comparable outcomes across strategies. Exact, normalized, numeric, JSON schema and required-fact checks score actual output strings. Code has no verified sandbox and returns missing. Headline quality excludes 12 Python tasks while cost and latency include all 96 requests.

For each proportion the Wilson interval uses a two-sided 95% normal quantile. These descriptive intervals assume independent prompts. For strategy comparisons, subtract the strong outcome on each prompt, average within equal-size families and bootstrap paired family means 2,000 times. Percentile endpoints are 2.5% and 97.5%. The lower quality endpoint must reach -0.05. With seven scored clusters this estimate is unstable. No multiple-comparison adjustment is applied. Overlapping intervals never establish equivalence.

Savings equal 100 times (strong mean cost minus strategy mean cost) divided by strong mean cost. Zero reference cost is undefined. Cost uses configured synthetic USD per million estimated input and output tokens. Router runs disable caching. Separate cache replay and loopback runs measure matching and operational effects.

The load client runs batches at 1, 10, 50 and 100 concurrency. Each default cell measures 100 requests. --duration sets seconds per cell instead of a fixed count. --warmup sets unmeasured seconds. Elevated test quotas isolate capacity. CPU and RSS include client and server. Inspect errors before comparing throughput. Every run replaces corresponding local artifacts.
