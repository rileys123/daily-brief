# daily-brief

Turns business and finance news from RSS feeds into a daily one-page briefing with source links.

## Sample output

"The TikTok settlement allegations raise questions about government handling of TikTok-linked funds, which may matter for policy and sentiment around the company and US-China tech relations [8](https://www.nytimes.com/2026/12/28/us/politics/tiktok-settlement-payment.html). Export-control concerns on Nvidia chips extend into the policy debate over China access [2](https://www.nytimes.com/2026/12/29/technology/nvidia-jensen-huang-megaspeed-china-ai-chips.html)[7](https://www.nytimes.com/2026/12/28/business/singapore-megaspeed-charges.html). Nothing else in today's items addresses technology policy."

Excerpt from the brief generated Dec 29, 2026. Sources: NYT

## How it works

```
RSS feeds (BBC, NYT, Fed)
        |
   fetch_feeds   ->  clean_articles (dates, 48h window, strip HTML, dedupe)
        |
   run_batch: one Haiku call per article -> validated JSON
        |
   select_top: score = recency + source + topic, max 3 per topic
        |
   generate_brief: second call, numbered items, citations checked in code
        |
   add_links -> briefs/YYYY-MM-DD.md   (+ a row in logs/runs.csv)
```

**Stage 1: one call per article.** Each article's title and RSS summary go to Claude Haiku 5.5 with a versioned prompt ('prompts/summarize_v5.txt'). The model returns JSON with a topic, region, one-line summary, a hedged "why it matters", affected assests, a finance-relevance flag, and an uncertainty flag. Code strips code fences, parses the JSON, checks the required fields and allowed topics, and retries one time. A failed article becomes 'None' and the run continues.

**Selection** Each article gets a score: 0.4 x recency + 0.2 x source + 0.4 x topic, with each part scaled 0 to 1. Failed and non-finance articles are dropped, at most 3 per topic gets kept, and the top 10 go forward. The weights are starting guesses and live as constants at the top of 'summarize.py'

**Stage 2: one briefing call.** The 10 summaries are numbered [1] through [10]. The model writes the brief and only cites by number. Code checks that every number is real, every item gets cited, every line carries a citation, and no URL appears. The code turns [n] into a Markdown link, so the model never writes a URL.

**Logging** Each run appends tokens, cost, and seconds to 'logs/runs.csv'. Summaries are saved after every article, and a warning prints if cost passes 5 cents.


## Setup
1. Install Python version 3.12 or newer 
2. Clone and enter the repo: 'git clone rileys123/daily-brief', then 'cd daily-brief'
3. Create and activate a virtual environment:
   - Windows: `python -m venv .venv`, then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv`, then `source .venv/bin/activate`
4. pip install -r requirements.txt
5. Create a '.env' file containing 'ANTHROPIC_API_KEY=insert_your_key'
6. Run from project root: python -m src.main 
Output: 'briefs/YYYY-MM-DD.md' and a new row in 'logs/runs.csv'

## Cost and speed
- Costs around $0.005 to $0.0075 and 24-34 seconds per run of 20 to 30 articles, from logs/runs.csv. For a busy day of about 75 articles, estimate around 2 cents.

## Design decisions
- Two stages: The cheap per-article step reads every article once, and the briefing step only sees 10 short summaries. Each stage has its own checks. The trade off is that errors can pass from stage 1 to 2.
- Used Claude Haiku model with thinking off: It thinks by default, and thinking tokens are billed as output which costs 5 times more per token than input. In a test, turning off thinking cut output from 176 tokens to 62. I used Haiku for brief as well for simplicity. 
- Numbered citations and linked URLs straight from code: The model would never write or make up an URL. Code validates the numbers and builds the links after.
- Specific error handling: code catches 'anthropic.APIError', not every error so that my own bugs stay visible, and a single failed article doesn't stop the run.
- Prompt versioning: Five summarizer prompts (plus one rejected) and one brief prompt saved as files, with what changed and why in 'prompts/PROMPT_LOG.md'

## Evaluation
I labeled 15 random summaries (fixed seed) against the original RSS text as faithful, minor error or unsupported claim. Prompt v5 had 15 of 15 faithful in the first labeling, and 14 of 15 (one minor error) when re-run and labeled more strictly; none had an unsupported claim, and 3 of 15 were exact copies of the feed sentence. A rewording prompt (v6) lowered copies to 2 but produced 4 minor errors, so I kept v5. These numbers come from a small, easy sample (holiday week), so the true error rate could still be around 20%. The more serious problems appeared in the brief, not the sample: an outside fact ("Western Asia") under a valid citation, and a guess from stage 1 repeated as fact. Full method, results and failure modes are in [EVALUATION.md](EVALUATION.md).

## Limitations
- The checks prove that a citation points to a real item, but it can't prove that the claim is true. Stage 2 can't tell facts from stage 1's assumptions. 
- In evaluating summaries, outputs vary on their own, so a 0% error rate in a sample doesn't prove complete accuracy for all summaries.
- Only three feeds, with no Asia source yet.

## Next steps
- Add a signal for news versus feature stories, and merge duplicate stories.
- Add an Asia feed and a daily schedule run.
- Test Sonnet against Haiku on the same 10 summaries and compare the briefs.
- Evaluate on more days.
- Build a dashboard from 'logs/runs.csv' and the article log.

## Data and attribution
Headlines and links come from public RSS feeds (BBC, NYT, Federal Reserve). The summaries are machine generated, and the sample briefs link to the original articles.