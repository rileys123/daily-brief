import feedparser

# source list of RSS feeds to fetch articles from
FEEDS = {
    "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "NYT Business": "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
    "Federal Reserve Press Releases": "https://www.federalreserve.gov/feeds/press_all.xml",
}


# fetches articles from the RSS feeds defined in FEEDS and returns a list of articles
def fetch_feeds():
    articleList = []
    for name, url in FEEDS.items():
        try:
            feed = feedparser.parse(url)
            if len(feed.entries) == 0:
                print(f"No entries found in {name}")
                continue
            for entry in feed.entries:
                article = {
                    "source": name,
                    "title": entry.get("title", ""),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", ""),
                    "summary": entry.get("summary", ""),
                }
                articleList.append(article)

        except Exception as e:
            print(f"Error processing entry in {name}: {e}")

    return articleList

