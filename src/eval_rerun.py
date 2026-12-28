import sys
import pandas as pd
from src.summarize import load_prompt, summarize_article

def norm(text):
    return text.replace("’", "'").replace("“", '"').replace("”", '"').strip()

def rerun(version):
    sheet = pd.read_csv("data/eval_sheet.csv")
    system_prompt = load_prompt(version)
    rows = []
    in_tokens = 0
    out_tokens = 0
    copies = 0
    for _, row in sheet.iterrows():
        result, t_in, t_out = summarize_article(row["title"], row["original_summary"], system_prompt)
        in_tokens += t_in
        out_tokens += t_out
        if result is None:
            print("FAILED:", row["title"])
            continue
        if norm(result["one_line_summary"]) == norm(row["original_summary"]):
            copies += 1
        rows.append({
            "title": row["title"],
            "original_summary": row["original_summary"],
            "one_line_summary": result["one_line_summary"],
            "region": result["region"],
            "affected_assets": ", ".join(result["affected_assets"]),
            "why_it_matters": result["why_it_matters"],
            "label": "",
            "note": "",
        })
    pd.DataFrame(rows).to_csv(f"data/eval_rerun_{version}.csv", index=False)
    print(f"{version}: {len(rows)}/15 parsed, exact copies: {copies}, tokens {in_tokens} in / {out_tokens} out")

if __name__ == "__main__":
    for version in sys.argv[1:]:
        rerun(version)