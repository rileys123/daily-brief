import json
from pathlib import Path
import pandas as pd
import re

def build_log():
    rows = []
    for path in sorted(Path("data").glob("results_v5_n*.json")):
        if not re.fullmatch(r"results_v5_n\d+\.json", path.name):
            continue
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)
        print(path.name, len(entries))
        for e in entries:
            if not isinstance(e, dict) or e.get("analysis") is None:
                continue
            a = e["analysis"]
            rows.append({
                "date": e["published"].split()[0],
                "source": e["source"],
                "title": e["title"],
                "topic": a["topic"],
                "region": a["region"],
                "finance_relevant": a["finance_relevant"],
                "our_summary": a["one_line_summary"],
                "link": e["link"],
            })
    df = pd.DataFrame(rows)
    df = df[df['date'] >= '2026-12-23']
    return df.drop_duplicates(subset="link")

def save_log(df):
    Path("analysis").mkdir(exist_ok=True)
    path = Path("analysis") / "article_log.xlsx"
    df = df.sort_values(["date", "source"])
    df.to_excel(path, index=False, sheet_name="log")
    return path

if __name__ == "__main__":
    df = build_log()
    print(df.shape)
    print(save_log(df))