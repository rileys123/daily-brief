import json
import random
import pandas as pd

with open("data/eval_results.json") as f:
    entries = json.load(f)
df = pd.read_csv("data/eval_articles.csv")
original = dict(zip(df["link"], df["summary"]))

good = [e for e in entries if e["analysis"] is not None]
random.seed(42) # run on the same random 15
sample = random.sample(good, 15)

rows = []
for e in sample:
    a = e["analysis"]
    rows.append({
        "title": e["title"],
        "original_summary": original.get(e["link"], "MISSING"),
        "one_line_summary": a["one_line_summary"],
        "region": a["region"],
        "affected_assets": ", ".join(a["affected_assets"]),
        "why_it_matters": a["why_it_matters"],
        "label": "",
        "note": "",
    })
pd.DataFrame(rows).to_csv("data/eval_sheet.csv", index=False)
print(len(rows), "rows written")