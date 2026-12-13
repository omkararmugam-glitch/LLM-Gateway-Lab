# Routing policies

| Name | Decision |
|---|---|
| always_cheap | Low-price reference |
| always_strong | Higher capability reference with fallible answers |
| rule_based | Compare length, token and turn thresholds and score math, programming, code fences, reasoning and structured output |
| learned | Use cheap when calibrated probability exceeds the frozen cutoff |
| cascade | Buffer cheap, reject visible failures or malformed requested JSON, then escalate if needed |

All strategies share Router.decide and the same provider manager. Features consume only validated message data and request controls. Fixture lookup stays inside Mock. The cheap model's checked training responses provide binary labels. DictVectorizer and StandardScaler feed logistic regression with three-fold sigmoid calibration. Validation maximizes F0.5, favoring precision. The resulting cutoff was 0.62. Missing weights trigger a visible rule fallback.

Classification diagnostics live in routing.json. Model selection and final answer quality differ because the stronger tier also makes mistakes. A plausible numeric error can pass the cascade checker. The learned router trailed the rules on this test sample. The synthetic difficulty schedule and limited feature representation restrict generalization.
