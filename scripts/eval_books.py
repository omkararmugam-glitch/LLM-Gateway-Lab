from scripts.notebooks import create


def charts(*names):
    return (
        "from IPython.display import Image\nfor name in "
        + repr(names)
        + ":\n    display(Image(filename=str(out/(name+'.png')),width=680))"
    )


create(
    "05_routing_evaluation",
    "Compare paired outcomes. Code tasks have missing scores by design.",
    "r=pd.read_csv(out/'requests.csv')\ndisplay(r.groupby('router').agg({'ok':['count','mean'],'cost':'mean','latency_ms':'median'}))",
    "display(pd.read_csv(out/'routing.csv')[['router','delta_ci','meets_margin']])",
    charts("quality", "confusion", "calibration"),
)
create(
    "06_semantic_cache_evaluation",
    "Inspect validation choices before reading frozen test results.",
    "import json\nselection=json.loads((out/'threshold.json').read_text())\ndisplay(selection,pd.read_csv(out/'cache_validation.csv'))",
    "d=pd.read_csv(out/'cache_test.csv')\ndisplay(d[d.threshold==selection['threshold']].T)",
    charts("hits", "precision"),
)
create(
    "07_cost_quality_latency_analysis",
    "Pareto points use observed means. Check paired intervals before drawing conclusions.",
    "d=pd.read_csv(out/'routing.csv')\ndisplay(d[['router','mean_cost','cost_delta_ci','savings_pct','meets_margin','p95']])",
    charts("pareto", "cost", "latency", "escalation", "utilization", "tokens"),
)
