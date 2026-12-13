import json
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from app.config import out


def report():
    if not all((out / f"{k}.json").exists() for k in ["routing", "cache_test"]):
        return "Not evaluated"
    r, c = [json.loads((out / f"{k}.json").read_text()) for k in ["routing", "cache_test"]]
    d = pd.DataFrame(r["results"]).set_index("router")
    cache = pd.DataFrame(c["results"]).set_index("threshold")
    sns.set_theme(style="whitegrid", palette="colorblind")

    def finish(name, title):
        plt.title("Simulated | " + title)
        plt.tight_layout()
        plt.savefig(out / (name + ".png"), dpi=140)
        plt.close()

    for name, cols, label in [
        ("cost", ["mean_cost"], "USD / request"),
        ("latency", ["mean_ms", "p95", "p99"], "Local latency (ms)"),
        ("escalation", ["escalated"], "Strong selection or cascade escalation"),
        ("utilization", ["cheap", "strong"], "Fraction using each tier"),
        ("tokens", ["input_tokens", "output_tokens"], "Total estimated tokens"),
    ]:
        d[cols].plot.bar(rot=15)
        finish(name, label)
    lo, hi = zip(*d.quality_ci, strict=False)
    plt.errorbar(d.index, d.quality, yerr=[d.quality - lo, hi - d.quality], fmt="o", capsize=6)
    plt.xticks(rotation=15)
    finish("quality", "Quality with Wilson 95% intervals")
    for pareto in [False, True]:
        best = -1
        points = []
        for k, row in d.sort_values("mean_cost").iterrows():
            x, y = row.mean_cost * 1e6, row.quality
            plt.scatter(x, y)
            plt.annotate(k, (x, y), xytext=(3, 4), textcoords="offset points")
            if y > best:
                points.append((x, y))
                best = y
        if pareto:
            plt.plot(*zip(*points, strict=False), ls="--")
        plt.margins(0.23)
        plt.xlabel("Micro-USD / request")
        plt.ylabel("Quality")
        finish(
            "pareto" if pareto else "tradeoff", "Pareto frontier" if pareto else "Quality and cost"
        )
    cache[["hit", "wrong_hit"]].plot(marker="o")
    finish("hits", "All hits / wrong fraction among hits")
    cache[["precision", "recall"]].plot(marker="o")
    finish("precision", "Match precision and recall")
    clf = r["classifier"]
    sns.heatmap(clf["matrix"], annot=True, fmt="d", cmap="Blues")
    plt.xlabel("Predicted acceptable")
    plt.ylabel("Actually acceptable")
    finish("confusion", "Cheap response classification")
    plt.plot(clf["mean"], clf["actual"], "o-")
    plt.plot([0, 1], [0, 1], "--")
    plt.xlabel("Predicted probability")
    plt.ylabel("Fraction acceptable")
    finish("calibration", "Calibration on scored test examples")
    selected = cache.loc[c["selected"]]
    text = f"""# Simulated experiment report

Run {r["id"]} · {r["date"]} · seed {r["seed"]} · dataset {r["dataset_hash"]}

{r["limitations"]} Paired family bootstrap with {r["config"]["evaluation"]["bootstrap"]} draws. The lower endpoint for quality difference must reach -{r["config"]["evaluation"]["margin"]} before interpreting savings as comparable quality. No multiplicity adjustment.

{d[["n", "scored", "excluded", "quality", "quality_ci", "mean_cost", "savings_pct", "mean_ms", "escalated", "meets_margin"]].to_markdown(floatfmt=".7g")}

## Differences from always strong

{d[["delta_ci", "cost_delta_ci"]].to_markdown()}

Learned minus rule-based quality was {d.loc["learned", "quality"] - d.loc["rule_based", "quality"]:.2%}. Classifier Brier score was {clf["brier"]:.3f}. No real model performance is implied.

## Cache replay

{c["method"]} validation threshold {c["selected"]}. {c["limitations"]}

{cache[["n", "hit", "precision", "recall", "wrong_matches", "bad_source", "wrong_hit", "incorrect"]].to_markdown()}

At the selected threshold, {selected.wrong_hit:.2%} of returned answers were incorrect. The denominator for incorrect is all requests. Small samples cannot establish safety on new domains.
"""
    for k in ["load", "stream", "failures"]:
        if (out / f"{k}.csv").exists():
            text += (
                "\n## Local simulated "
                + k
                + "\n\n"
                + pd.read_csv(out / f"{k}.csv").to_markdown(index=False, floatfmt=".4g")
                + "\n"
            )
    Path("docs/experiment_report.md").write_text(text, encoding="utf8")
    (out / "report.md").write_text(text, encoding="utf8")
    return "docs/experiment_report.md"


if __name__ == "__main__":
    print(report())
