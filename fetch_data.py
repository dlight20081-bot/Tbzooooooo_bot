import feedparser
import json
import os
import re
from datetime import datetime

CACHE_DIR = "cache"
NEWS_FILE = os.path.join(CACHE_DIR, "news.json")
MATCHES_FILE = os.path.join(CACHE_DIR, "matches.json")

# BBC Sport Football RSS (no API key needed)
BBC_FOOTBALL_RSS = "https://feeds.bbci.co.uk/sport/football/rss.xml"


def ensure_cache_dir():
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)


def clean_text(text):
    if not text:
        return ""
    # Remove HTML tags
    text = re.sub(r"<[^>]+>", "", text)
    # Remove extra whitespace
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_news():
    """Fetch football news from BBC Sport RSS and save to cache."""
    ensure_cache_dir()
    try:
        feed = feedparser.parse(BBC_FOOTBALL_RSS)
        if getattr(feed, "bozo", False):
            print("RSS feed invalid or unreachable")
            return []

        news = []
        for entry in feed.entries[:15]:
            title = clean_text(entry.get("title", ""))
            link = entry.get("link", "")
            summary = clean_text(entry.get("summary", ""))
            published = entry.get("published", "")

            if title:
                news.append({
                    "title": title,
                    "link": link,
                    "summary": summary,
                    "published": published
                })

        with open(NEWS_FILE, "w", encoding="utf-8") as f:
            json.dump(news, f, ensure_ascii=False, indent=2)

        print(f"Fetched {len(news)} news items")
        return news
    except Exception as e:
        print(f"Error fetching news: {e}")
        return []


def fetch_matches():
    """
    Since free match schedule sources without API keys are unreliable,
    we extract match-related headlines from the RSS feed as a fallback.
    The bot will show these as 'match updates'.
    """
    ensure_cache_dir()
    try:
        feed = feedparser.parse(BBC_FOOTBALL_RSS)
        if getattr(feed, "bozo", False):
            return []

        matches = []
        for entry in feed.entries[:10]:
            title = clean_text(entry.get("title", ""))
            link = entry.get("link", "")
            # Filter entries that look like match reports or fixtures
            keywords = ["vs", "v", "beat", "draw", "win", "lose", "score", "match", "fixture"]
            lower_title = title.lower()
            if any(kw in lower_title for kw in keywords):
                matches.append({
                    "title": title,
                    "link": link
                })

        # If no match-like entries found, use top headlines as fallback
        if not matches:
            for entry in feed.entries[:8]:
                matches.append({
                    "title": clean_text(entry.get("title", "")),
                    "link": entry.get("link", "")
                })

        with open(MATCHES_FILE, "w", encoding="utf-8") as f:
            json.dump(matches, f, ensure_ascii=False, indent=2)

        print(f"Fetched {len(matches)} match updates")
        return matches
    except Exception as e:
        print(f"Error fetching matches: {e}")
        return []


def fetch_all():
    fetch_news()
    fetch_matches()


if __name__ == "__main__":
    fetch_all()
