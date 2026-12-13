# Simulated experiment report

Run fe75b287fa6e46a894bc93a9523a7894 · 2026-12-13T15:09:01.232143+00:00 · seed 42 · dataset a099dccc41584276cdb518592baabaa81e9cb5960caa5965fe1ae5d372789284

Simulated, no cache or HTTP. Code excluded from quality. Few independent families. Wilson intervals are descriptive at prompt level. Paired family bootstrap with 2000 draws. The lower endpoint for quality difference must reach -0.05 before interpreting savings as comparable quality. No multiplicity adjustment.

| router        |   n |   scored |   excluded |   quality | quality_ci                             |    mean_cost |   savings_pct |   mean_ms |   escalated | meets_margin   |
|:--------------|----:|---------:|-----------:|----------:|:---------------------------------------|-------------:|--------------:|----------:|------------:|:---------------|
| always_cheap  |  96 |       84 |         12 | 0.7619048 | [0.660649336928769, 0.840253091044504] | 1.027083e-05 |      93.4411  |  23.00664 |   0         | False          |
| always_strong |  96 |       84 |         12 | 0.9047619 | [0.823173644050073, 0.950948290090441] | 0.0001565937 |       0       |  53.8514  |   0         | True           |
| rule_based    |  96 |       84 |         12 | 0.8690476 | [0.780539270768134, 0.92527778683057]  | 0.0001267    |      19.09    |  46.28083 |   0.75      | False          |
| learned       |  96 |       84 |         12 | 0.8214286 | [0.726055775484019, 0.888688113392271] | 3.876667e-05 |      75.2438  |  28.56551 |   0.15625   | False          |
| cascade       |  96 |       84 |         12 | 0.8928571 | [0.808753854836555, 0.942599787123355] | 4.020833e-05 |      74.32316 |  31.5857  |   0.1666667 | True           |

## Differences from always strong

| router        | delta_ci                                 | cost_delta_ci                            |
|:--------------|:-----------------------------------------|:-----------------------------------------|
| always_cheap  | [-0.19047619047619, -0.083333333333333]  | [-0.000180256770833, -0.000116485416667] |
| always_strong | [0.0, 0.0]                               | [0.0, 0.0]                               |
| rule_based    | [-0.083333333333333, 0.0]                | [-7.138296875e-05, 0.0]                  |
| learned       | [-0.154761904761905, -0.023809523809524] | [-0.000160449479167, -8.7768645833e-05]  |
| cascade       | [-0.047619047619048, 0.023809523809524]  | [-0.00013999421875, -9.4965e-05]         |

Learned minus rule-based quality was -4.76%. Classifier Brier score was 0.160. No real model performance is implied.

## Cache replay

tf-idf validation threshold 0.7. Pair replay with seeded incorrect source labels. Estimated avoidance from measured mock generation minus matching time, excluding storage/network.

|   threshold |   n |       hit |   precision |   recall |   wrong_matches |   bad_source |   wrong_hit |   incorrect |
|------------:|----:|----------:|------------:|---------:|----------------:|-------------:|------------:|------------:|
|        0.7  |  88 | 0.295455  |           1 |    0.65  |               0 |            4 |    0.153846 |   0.0454545 |
|        0.75 |  88 | 0.261364  |           1 |    0.575 |               0 |            3 |    0.130435 |   0.0340909 |
|        0.8  |  88 | 0.181818  |           1 |    0.4   |               0 |            3 |    0.1875   |   0.0340909 |
|        0.85 |  88 | 0.113636  |           1 |    0.25  |               0 |            2 |    0.2      |   0.0227273 |
|        0.9  |  88 | 0.0909091 |           1 |    0.2   |               0 |            1 |    0.125    |   0.0113636 |
|        0.92 |  88 | 0.0909091 |           1 |    0.2   |               0 |            1 |    0.125    |   0.0113636 |
|        0.95 |  88 | 0.0909091 |           1 |    0.2   |               0 |            1 |    0.125    |   0.0113636 |
|        0.98 |  88 | 0.0909091 |           1 |    0.2   |               0 |            1 |    0.125    |   0.0113636 |

At the selected threshold, 15.38% of returned answers were incorrect. The denominator for incorrect is all requests. Small samples cannot establish safety on new domains.

## Local simulated load

| simulated   | router        |   concurrency | mode     |   n |    rps |   success_rps |      p50 |      p95 |      p99 |   error_rate |   http429 |   queue_ms |   hit_rate |   cpu_percent |   rss_mb |   mock_ms |
|:------------|:--------------|--------------:|:---------|----:|-------:|--------------:|---------:|---------:|---------:|-------------:|----------:|-----------:|-----------:|--------------:|---------:|----------:|
| True        | always_cheap  |             1 | off      | 100 |  34.49 |         34.49 |   31.35  |   36.59  |   37.77  |            0 |         0 |   0.003069 |          0 |          16.7 |    190   |     15.36 |
| True        | always_strong |             1 | off      | 100 |  17.22 |         17.22 |   61.82  |   81.8   |   83.65  |            0 |         0 |   0.003345 |          0 |          11.3 |    190.1 |     46.5  |
| True        | rule_based    |             1 | cold     | 100 |  16.45 |         16.45 |   62.84  |   84.5   |   97.37  |            0 |         0 |   0.003025 |          0 |          13.1 |    190.3 |     46.5  |
| True        | rule_based    |             1 | warm     | 100 | 259.8  |        259.8  |    3.814 |    4.473 |    5.542 |            0 |         0 |   0.001671 |          1 |          87.9 |    190.3 |      0    |
| True        | rule_based    |             1 | semantic | 100 | 191.6  |        191.6  |    5.07  |    6.096 |    6.529 |            0 |         0 |   0.001736 |          1 |         103   |    190.7 |      0    |
| True        | always_cheap  |            10 | off      | 100 |  30.36 |         30.36 |  167.7   |  316.1   |  378.3   |            0 |         0 |   0.001908 |          0 |          25.1 |    194.4 |     15.36 |
| True        | always_strong |            10 | off      | 100 |  31.08 |         31.08 |  171.6   |  329.6   |  346.9   |            0 |         0 |   0.001741 |          0 |          28.6 |    194.4 |     46.5  |
| True        | rule_based    |            10 | cold     | 100 |  27.73 |         27.73 |  199     |  379.7   |  455.9   |            0 |         0 |   0.002861 |          0 |          42   |    195.1 |     46.5  |
| True        | rule_based    |            10 | warm     | 100 | 165.6  |        165.6  |   43.95  |   56.56  |   58.04  |            0 |         0 |   0.001741 |          1 |          89.7 |    195.1 |      0    |
| True        | rule_based    |            10 | semantic | 100 | 138.7  |        138.7  |   51.49  |   68.41  |   69.52  |            0 |         0 |   0.001845 |          1 |          97.9 |    195.1 |      0    |
| True        | always_cheap  |            50 | off      | 100 |  55.11 |         55.11 |  407.1   |  802.9   |  881.6   |            0 |         0 | 122.2      |          0 |          51.3 |    203.1 |     15.36 |
| True        | always_strong |            50 | off      | 100 |  39    |         39    |  633     | 1075     | 1327     |            0 |         0 | 208.6      |          0 |          36.6 |    206.2 |     46.5  |
| True        | rule_based    |            50 | cold     | 100 |  35.06 |         35.06 |  783.5   | 1282     | 1410     |            0 |         0 | 279        |          0 |          36.1 |    210   |     46.5  |
| True        | rule_based    |            50 | warm     | 100 | 145.8  |        145.8  |  241.2   |  319.4   |  328.6   |            0 |         0 |  38.04     |          1 |          95.5 |    211.6 |      0    |
| True        | rule_based    |            50 | semantic | 100 | 123    |        123    |  281.6   |  374.5   |  397.3   |            0 |         0 |  51.76     |          1 |         103.8 |    215   |      0    |
| True        | always_cheap  |           100 | off      | 100 |  59.98 |         59.98 |  738.7   | 1227     | 1527     |            0 |         0 | 310.6      |          0 |          50.5 |    211.9 |     15.36 |
| True        | always_strong |           100 | off      | 100 |  45.49 |         45.49 | 1186     | 1981     | 2131     |            0 |         0 | 649.5      |          0 |          58.9 |    216.4 |     46.5  |
| True        | rule_based    |           100 | cold     | 100 |  42.84 |         42.84 | 1313     | 2104     | 2255     |            0 |         0 | 691.5      |          0 |          37.6 |    220.9 |     46.5  |
| True        | rule_based    |           100 | warm     | 100 |  86.75 |         86.75 |  718.6   | 1012     | 1131     |            0 |         0 | 270.1      |          1 |          98.7 |    211.3 |      0    |
| True        | rule_based    |           100 | semantic | 100 |  51.38 |         51.38 | 1285     | 1712     | 1883     |            0 |         0 | 455.8      |          1 |         100.8 |    215.8 |      0    |

## Local simulated stream

| simulated   | router   | cancel   |   ttft_ms |   inter_chunk_ms |   total_ms | next_cache   |
|:------------|:---------|:---------|----------:|-----------------:|-----------:|:-------------|
| True        | cascade  | False    |     26.89 |          0.09249 |      35.23 | exact        |
| True        | cascade  | False    |     42.46 |          0.08324 |      50.05 | exact        |
| True        | cascade  | False    |     44.78 |          0.2442  |      64.85 | exact        |
| True        | cascade  | True     |     44.1  |        nan       |      45.78 | miss         |
| True        | cascade  | True     |     56.1  |        nan       |      57.28 | miss         |
| True        | cascade  | True     |     29.87 |        nan       |      31.74 | miss         |

## Local simulated failures

| simulated   | scenario             | router        |   status | model       |   fallback | state   | errors          |
|:------------|:---------------------|:--------------|---------:|:------------|-----------:|:--------|:----------------|
| True        | cheap unavailable    | always_cheap  |      200 | mock-strong |          1 | open    | ['unavailable'] |
| True        | open                 | always_cheap  |      200 | mock-strong |          1 | open    | []              |
| True        | recovery             | always_cheap  |      200 | mock-cheap  |          0 | closed  | []              |
| True        | strong unavailable   | always_strong |      200 | mock-cheap  |          1 | open    | ['unavailable'] |
| True        | timeout              | always_cheap  |      200 | mock-cheap  |          0 | closed  | ['timeout']     |
| True        | temporary limit      | always_cheap  |      200 | mock-cheap  |          0 | closed  | ['429']         |
| True        | budget               | always_cheap  |      402 | nan         |        nan | closed  | nan             |
| True        | saturation           | always_cheap  |      503 | nan         |        nan | closed  | nan             |
| True        | busy                 | always_cheap  |      200 | mock-cheap  |          0 | closed  | ['timeout']     |
| True        | 8 duplicates, 1 call | rule_based    |      200 | nan         |        nan | nan     | nan             |
