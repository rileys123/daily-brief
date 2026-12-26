from src.feeds import fetch_feeds
from src.clean import clean_articles, save_articles
from src.summarize import run_batch, select_top, generate_brief, add_links, save_brief, calculate_cost
import pandas as pd
import time


def main():
    start = time.time()
    articles = fetch_feeds() # fetch feeds
    date_str = pd.Timestamp.now().strftime("%Y-%m-%d")
    df = clean_articles(articles) # clean articles
    print(f"{len(df)} articles after cleaning")
    articles_path = save_articles(df)
    print(articles_path)
    results, summary_input_tokens, summary_output_tokens = run_batch("v5", df, n=len(df)) # summarize
    picked = select_top(results, now = pd.Timestamp.now(tz="UTC"), limit=10, max_per_topic=3) # select items

    text, brief_input_tokens, brief_output_tokens = generate_brief(picked) # brief 
    

    total_input_tokens = summary_input_tokens + brief_input_tokens
    total_output_tokens = summary_output_tokens + brief_output_tokens
    cost = calculate_cost(total_input_tokens, total_output_tokens)
    print(f"Cost: ${cost:.6f}")
    seconds = time.time() - start
    print(f"Time elapsed: {seconds:.0f}")

    if text is None:
        print("Nothing generated.")
        return
    
    linked_text = add_links(text, picked)
    brief_path = save_brief(linked_text, date_str) # save
    print(brief_path)

if __name__ == "__main__":
    main()