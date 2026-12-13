from scripts.notebooks import create

create(
    "03_feature_engineering",
    "Inspect observable training features only. No reference text enters the classifier.",
    "from evaluation.train_router import labeled\nx,y = labeled('train')\nfeatures=pd.DataFrame(x)\ndisplay(features.describe().T)",
    "sns.heatmap(features.corr(),center=0,cmap='vlag'); plt.show()",
)
create(
    "04_learned_router_training",
    "Fit calibrated logistic regression. F0.5 on validation weights cheap-route precision more heavily than recall. Restart the server to reload.",
    "from evaluation.train_router import train\nrun=train()\ndisplay(run)",
    "v=run['validation']\nplt.plot(v['mean'],v['actual'],'o-'); plt.plot([0,1],[0,1],'--'); plt.xlabel('Predicted'); plt.ylabel('Observed'); plt.show()",
)
