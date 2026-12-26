import json # write dictionary as plain text, model sends text that looks like dictionary, json.loads() converts it to a dictionary
from pathlib import Path

import anthropic
from dotenv import load_dotenv

import pandas as pd
import re

load_dotenv() # load key from .env
client = anthropic.Anthropic(max_retries=5) # picks up the API key automatically

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 400
INPUT_TOKEN_COST = 0.1 # per million tokens
OUTPUT_TOKEN_COST = 0.5 # per million tokens
BUDGET_WARNING = 0.05 # 5 cents

# list of keys dictionary returned by the model must have
REQUIRED_FIELDS = [
    "topic", "region", "one_line_summary", 
    "why_it_matters", "affected_assets", "uncertain",
    "finance_relevant",
]

# list of allowed values for the "topic" field in the dictionary returned by the model
VALID_TOPICS = [
    "macro", "central banks", "equities", "credit", "rates/FX",
    "commodities", "geopolitics", "tech/AI", "other",
]

# assign weights to different sources
SOURCE_WEIGHTS = {
    "BBC Business": 0.3,
    "NYT Business": 0.3,
    "Federal Reserve Press Releases": 0.4,
}

# weights for recency, source, topic
W1, W2, W3 = 0.4, 0.2, 0.4

# topic values, starting guesses, assigning 0.1-0.9: 
# central banks ranks high due to control over monetary policy, interest rates, money supply
# rates/FX also ranks high; bond markets and currency markets 
TOPIC_VALUES = {
    "macro": 0.7, "central banks": 0.9, "equities": 0.4, "credit": 0.6, "rates/FX": 0.8,
    "commodities": 0.2, "geopolitics": 0.5, "tech/AI": 0.3, "other": 0.1,
}

# load the prompt and build the message
def load_prompt(version, kind="summarize"):
    path = Path("prompts") / f"{kind}_{version}.txt"
    return path.read_text()

def build_user_message(title, summary):
    return f"Title: {title}\nSummary: {summary}"

# call the model with the system prompt and user message, return the text output
def call_model(system_prompt, user_message, max_tokens = MAX_TOKENS):
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
        thinking={"type": "disabled"}
    )
    for block in response.content:
        if block.type == "text":
            return block.text, response.usage
    return None, None

# strip the ```json wrapper if the model added one
def strip_fences(text):
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()

# parse the text output from the model into a dictionary, return None if it can't be parsed
def parse_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None

# checklist to validate that the dictionary has all required fields and valid values
def validate(data):
    if not isinstance(data, dict): # check that data is a dictionary
        return False
    for field in REQUIRED_FIELDS: # check that all required fields are present
        if field not in data:
            return False
    if data["topic"] not in VALID_TOPICS: # check that the topic is valid
        return False
    if not isinstance(data["finance_relevant"], bool): # check new field is true/false value
        return False
    return True

def summarize_article(title, summary, system_prompt):
    user_message = build_user_message(title, summary)
    input_token_usage = 0
    output_token_usage = 0
    for attempt in range(2): # try twice
        try: 
            raw_text, raw_usage = call_model(system_prompt, user_message)
            if raw_usage is None:
                continue
            input_token_usage += raw_usage.input_tokens
            output_token_usage += raw_usage.output_tokens
            if raw_text is None:
                continue
            data = parse_json(strip_fences(raw_text))
            if validate(data):
                return data, input_token_usage, output_token_usage
        except anthropic.APIError as e:
            print(f"Error on '{title}': {e}")
            return None, input_token_usage, output_token_usage
    return None, input_token_usage, output_token_usage

# debug version of summarize_article that prints out the raw output from the model and the parsed dictionary
'''def summarize_article(title, summary, system_prompt):
    user_message = build_user_message(title, summary)
    for attempt in range(2):
        raw = call_model(system_prompt, user_message)
        print(f"--- attempt {attempt} ---")
        print("RAW:", repr(raw))
        if raw is None:
            continue
        data = parse_json(strip_fences(raw))
        print("PARSED:", data)
        print("VALID:", validate(data))
        if validate(data):
            return data
    return None'''

# run versions side by side
def run_batch(version, df, n=10):
    system_prompt = load_prompt(version)
    results = [] # list of dictionaries
    successes = 0
    input_tokens = 0
    output_tokens = 0
    warning_printed = False
    for _, row in df.head(n).iterrows():
        result, result_input_tokens, result_output_tokens = summarize_article(row["title"], row["summary"], system_prompt)
        entry = {"title": row["title"], "link": row["link"], "source": row["source"], "published": str(row["published"]), "analysis": result}
        results.append(entry)

        with open(f"data/results_{version}_n{n}.json", "w") as f:
            json.dump(results, f, indent=2) # write a python dictionary out to a file as JSON text

        input_tokens += result_input_tokens
        output_tokens += result_output_tokens
        running_cost = calculate_cost(input_tokens, output_tokens)
        if running_cost >= BUDGET_WARNING and not warning_printed:
            print(f"Warning: running cost above ${BUDGET_WARNING:.2f}.")
            warning_printed = True
        if result is not None:
            successes = successes + 1
    cost = calculate_cost(input_tokens, output_tokens)
    print(f"{version}: {successes}/{n} parsed. {input_tokens} input tokens used. {output_tokens} output tokens used. total cost: ${cost:.6f}")

    return results, input_tokens, output_tokens

def calculate_cost(input_tokens, output_tokens):
    input_cost = input_tokens * INPUT_TOKEN_COST / 1000000
    output_cost = output_tokens * OUTPUT_TOKEN_COST / 1000000
    return input_cost + output_cost

def recency_score(published, now=None):
    if now is None:
        now = pd.Timestamp.now(tz="UTC") # use current time
    age_hours = (now - pd.to_datetime(published)).total_seconds() / 3600 # time difference in hours
    return max(0, 1 - age_hours / 48)

def score_entry(entry, now=None):
    if entry.get("analysis") is None or entry["analysis"]["finance_relevant"] is False:
        return 0
    recency = recency_score(entry["published"], now)
    topic = entry["analysis"]["topic"]
    return W1*recency + W2*SOURCE_WEIGHTS.get(entry.get("source"), 0.5) + W3*TOPIC_VALUES[topic]

def get_score(pair):
    return pair[0]

def select_top(entries, now, limit=10, max_per_topic=3):
    scored = []

    # score everything, skip zeros, and store (score, entry) pairs
    for entry in entries:
        score = score_entry(entry, now=now)
        if score == 0:
            continue
        scored.append((score, entry))
    scored = sorted(scored, key = get_score, reverse = True) # sort by score highest to lowest

    
    picked = []
    topic_counts = {}
    for score, entry in scored:
        topic = entry["analysis"]["topic"]
        if topic_counts.get(topic, 0) >= max_per_topic:
            continue
        picked.append(entry)
        topic_counts[topic] = topic_counts.get(topic, 0) + 1

        if len(picked) == limit:
            break
    return picked


def build_brief_input(picked):
    brief_input = ""
    for index, entry in enumerate(picked, start=1):
        a = entry["analysis"]
        brief_input += f"[{index}] \nTopic: {a["topic"]} \nRegion: {a["region"]} \nOne line summary: {a["one_line_summary"]} \nWhy it matters: {a["why_it_matters"]} \nSource: {entry["source"]} \nPublished: {entry["published"]} \n\n"
    return brief_input

def check_citations(text, n_items):
    numbers_as_str = re.findall(r"\[(\d+)\]", text)
    numbers = set()
    for w in numbers_as_str:
        numbers.add(int(w))
    if not numbers:
        return False
    full_list = list(range(1, n_items+1))
    missing_numbers = list(set(full_list) - set(numbers))
    if missing_numbers:
        return False
    for number in numbers:
        if int(number) < 1 or int(number) > n_items:
            return False
    if not every_line_cited(text):
        return False
    return True

def every_line_cited(text):
    for line in text.split("\n"):
        line = line.strip()
        if line == "" or line.startswith("##"):
            continue
        if line.startswith("Nothing in today"):
            continue
        if not re.search(r"\[\d+\]", line):
            return False
    return True

def generate_brief(picked):
    system_prompt = load_prompt("v1", kind="brief")
    user_message = build_brief_input(picked)
    input_tokens = 0
    output_tokens = 0
    for attempt in range(2): # try twice
        try:
            text, usage = call_model(system_prompt, user_message, max_tokens=1500)
        except anthropic.APIError as e:
            print(f"Brief Error: {e}")
            return None, input_tokens, output_tokens
        if usage is None:
            continue
        input_tokens += usage.input_tokens
        output_tokens += usage.output_tokens
        if text is not None and check_citations(text, len(picked)) and "http" not in text:
            return text, input_tokens, output_tokens
    return None, input_tokens, output_tokens

def add_links(text, picked):
    def fix(match):
        num = int(match.group(1))
        link = picked[num-1]["link"]
        return f"[{num}]({link})"
    return re.sub(r"\[(\d+)\]", fix, text)

def save_brief(text, date_str):
    Path("briefs").mkdir(exist_ok=True) 
    path = Path("briefs") / f"{date_str}.md"
    path.write_text(text, encoding="utf-8")
    return path

if __name__ == "__main__":

    df = pd.read_csv("data/articles_2026-12-17.csv")

    # run_batch("v1", df)
    # run_batch("v2", df)
    # run_batch("v3", df)
    # run_batch("v4", df, n=30)

    # run_batch("v5", df, n=10)
    now = pd.to_datetime(df["published"]).max()
    with open("data/results_v5_n10.json") as f:
        entries = json.load(f)
    
    # for e in entries:
    #   print(round(score_entry(e, now), 3), e["analysis"]["topic"] if e["analysis"] else None, e["title"][:50])
    top = select_top(entries, now, limit=10, max_per_topic=3)

    # print(build_brief_input(top))
    # run_batch("v5", df, n=30)

    # run_batch("v5", df, n=3)
    brief, bi, bo = generate_brief(top)

    print(save_brief("## Test\nHello [1] € test", "2026-12-25"))
    '''print(brief)
    if brief is not None:
        print(len(brief.split()), "words", bi, bo, f"${calculate_cost(bi, bo):.6f}")
    else:
        print("Both attempts failed")

    print(build_brief_input(top))
    '''
    # if brief is not None:
    #    print(add_links(brief, top))
    # explainer rule: UK rates explainer only loses slot due to diversity rule, limitation of penalizing on a flag (uncertain) the model sometimes gets wrong


