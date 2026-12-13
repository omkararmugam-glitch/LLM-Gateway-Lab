from scripts.notebooks import create

create(
    "08_load_testing_analysis",
    "Loopback simulation. Inspect errors before interpreting throughput.",
    "d=pd.read_csv(out/'load.csv')\ndisplay(d.groupby(['mode','router']).error_rate.max())",
    "for metric in ['success_rps','p95','queue_ms','rss_mb']:\n    sns.lineplot(data=d,x='concurrency',y=metric,hue='mode',style='router',markers=True); plt.show()",
    "display(pd.read_csv(out/'stream.csv'),pd.read_csv(out/'failures.csv'))",
)
