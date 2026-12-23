import json # write dictionary as plain text, model sends text that looks like dictionary, json.loads() converts it to a dictionary
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv() # load key from .env
client = anthropic.Anthropic(max_retries=5) # picks up the API key automatically

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 400
INPUT_TOKEN_COST = 0.1 # per million tokens
OUTPUT_TOKEN_COST = 0.5 # per million tokens
BUDGET_WARNING = 0.00035 # 5 cents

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

# load the prompt and build the message
def load_prompt(version):
    path = Path("prompts") / f"summarize_{version}.txt"
    return path.read_text()

def build_user_message(title, summary):
    return f"Title: {title}\nSummary: {summary}"

# call the model with the system prompt and user message, return the text output
def call_model(system_prompt, user_message):
    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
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
    results = []
    successes = 0
    input_tokens = 0
    output_tokens = 0
    running_cost = 0
    warning_printed = False
    for _, row in df.head(n).iterrows():
        result, result_input_tokens, result_output_tokens = summarize_article(row["title"], row["summary"], system_prompt)
        results.append(result)
        input_tokens += result_input_tokens
        output_tokens += result_output_tokens
        running_cost = calculate_cost(input_tokens, output_tokens)
        if running_cost >= BUDGET_WARNING and warning_printed == False:
            print(f"Warning: running cost above {BUDGET_WARNING}")
            warning_printed = True
        if result is not None:
            successes = successes + 1
    cost = calculate_cost(input_tokens, output_tokens)
    print(f"{version}: {successes}/{n} parsed. {input_tokens} input tokens used. {output_tokens} output tokens used. total cost: ${cost:.6f}")

    with open(f"data/results_{version}_n{n}.json", "w") as f:
        json.dump(results, f, indent=2) # write a python dictionary out to a file as JSON text
    return results

def calculate_cost(input_tokens, output_tokens):
    input_cost = input_tokens * INPUT_TOKEN_COST / 1000000
    output_cost = output_tokens * OUTPUT_TOKEN_COST / 1000000
    return input_cost + output_cost



if __name__ == "__main__":
    import pandas as pd

    df = pd.read_csv("data/articles_2026-12-17.csv")

    # run_batch("v1", df)
    # run_batch("v2", df)
    # run_batch("v3", df)
    # run_batch("v4", df, n=30)

    # run_batch("v5", df, n=10)
    # run_batch("v5", df, n=30)

    run_batch("v5", df, n=3)

    


