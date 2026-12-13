from scripts.notebooks import create

data = """df = pd.concat([pd.DataFrame(load(k)).assign(split=k) for k in ('train','validation','test')])
df['prompt'] = df.messages.map(str)
df['length'] = df.prompt.str.len()
df['estimated_tokens'] = (df.length + 3)//4"""
create(
    "01_data_understanding",
    "Inspect completeness, uniqueness and grouping before fitting.",
    data,
    "display(df.groupby(['category','split']).size().unstack())",
    "df.isna().sum().plot.bar(title='Missing values'); plt.show()\ndf.prompt.duplicated().value_counts().plot.bar(title='Repeated prompts'); plt.show()",
    "assert df.groupby('template_family_id').split.nunique().max()==1",
)
create(
    "02_exploratory_data_analysis",
    "Counts across splits. Length includes serialized history. Token counts are proxies.",
    data,
    "for col in ['category','difficulty','split','template_family_id']:\n    df[col].value_counts().plot.bar(figsize=(12,3),title=col)\n    plt.show()",
    "for col in ['length','estimated_tokens']:\n    sns.histplot(data=df,x=col,hue='split'); plt.show()",
)
