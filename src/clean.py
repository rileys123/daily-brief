import pandas as pd
from bs4 import BeautifulSoup
from pathlib import Path
import datetime

# converts the "published" column of a DataFrame to datetime objects
def parse_dates(df):
    df["published"] = pd.to_datetime(df["published"], format="mixed", utc=True)
    return df

# filters a DataFrame to only include articles published in the last 48 hours
def filter_recent(df, hours = 48):
    cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=hours)
    return df[df["published"] >= cutoff] # returns a DataFrame with only articles published in the last 48 hours

# removes HTML tags from the "summary" column of a DataFrame
def strip_html(df):
    df = df.copy()  # Create a copy of the DataFrame to avoid modifying the original
    df["summary"] = df["summary"].apply(lambda x: BeautifulSoup(x, "html.parser").get_text(" ", strip=True))
    return df

# remove duplicates in link and title
def dedupe(df):
    df = df.copy()
    # drop duplicates based on the "link" column, keeping the first occurrence
    df["link_key"] = df["link"].str.split("?").str[0]  # create link_key column by removing query parameters from the link
    df = df.drop_duplicates(subset="link_key", keep="first")  # drop duplicates based on link_key, keeping the first occurrence
    
    
    # drop duplicates based on the "title" column
    df["title_key"] = (df["title"].str.lower()  # all lowercase
        .str.replace(r"[^\w\s]", "", regex=True) # remove punctuation
        .str.replace(r"\s+", " ", regex=True) # replace multiple spaces with a single space
        .str.strip() # trim ends
    )
    df = df.drop_duplicates(subset="title_key", keep="first")  # drop duplicates based on title_key, keeping the first occurrence

    df = df.drop(columns=["link_key", "title_key"])  # drop the temporary columns used for deduplication
    return df


def clean_articles(articles, hours = 48):
    df = pd.DataFrame(articles)
    df = parse_dates(df)
    df = filter_recent(df, hours=hours)
    df = strip_html(df)
    df = dedupe(df)
    return df

def save_articles(df):
    Path("data").mkdir(exist_ok=True) # make the folder if it doesn't exist
    date = datetime.date.today().isoformat()
    filename = f"data/articles_{date}.csv"
    df.to_csv(filename, index=False)
    return filename