import calendar
import hashlib
import html
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import feedparser
import requests
ENGLISH_STOP_WORDS = set(
    "a an and are as at be by for from has have he in is it its of on or that the "
    "this to was were will with you your they their how what who why when which".split()
)

FEEDS = [
    ("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss", "India"),
    ("Indian Express", "https://indianexpress.com/section/india/feed/", "India"),
    ("NDTV", "https://feeds.feedburner.com/ndtvnews-india-news", "India"),
    ("Times of India", "https://timesofindia.indiatimes.com/rssfeeds/-2128936835.cms", "India"),
    ("Economic Times", "https://economictimes.indiatimes.com/rssfeedstopstories.cms", "Business"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml", "World"),
    ("TechCrunch", "https://techcrunch.com/feed/", "Technology"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml", "World"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/asia/india/rss.xml", "India"),
    ("BBC", "https://feeds.bbci.co.uk/sport/rss.xml", "Sports"),
    ("NASA", "https://www.nasa.gov/feed/", "Science"),
    ("NPR", "https://feeds.npr.org/1006/rss.xml", "Business"),
    ("The Guardian", "https://www.theguardian.com/technology/rss", "Technology"),
    ("The Guardian", "https://www.theguardian.com/environment/rss", "Environment"),
    ("BBC", "https://feeds.bbci.co.uk/news/health/rss.xml", "Health"),
]
RULES = {
    "Technology": "ai software tech technology chip robot computing apple google cybersecurity",
    "Business": "economy markets stocks trade business inflation bank rates",
    "Politics": "election elections minister vote parliament president congress government",
    "Sports": "football cricket tennis match league olympics cup sport",
    "Entertainment": "actor movie music film cinema album festival",
    "Science": "space nasa research moon planet astronomy scientists mars",
    "Health": "health medical hospital vaccine cancer disease patients",
    "Education": "school schools education students university teachers exams",
    "World": "war peace border international diplomacy conflict",
    "Environment": "climate emissions environment wildlife pollution forests energy",
}
DATA = Path(__file__).parent / "data"


def clean(value):
    return " ".join(re.sub("<[^>]+>", " ", html.unescape(value or "")).split())


def categorize(words, hint):
    scores = {k: sum(words[w] for w in terms.split()) + (k == hint)
              for k, terms in RULES.items()}
    return max(scores, key=scores.get) if any(scores.values()) else "General"


def valid(url):
    return urlsplit(url).scheme in ("http", "https") and bool(urlsplit(url).hostname)


def process(entry, source, hint):
    title = clean(entry.get("title"))
    url = entry.get("link", "").split("#")[0]
    if not title or not valid(url):
        return
    desc = clean(entry.get("summary"))[:220]
    words = Counter(w for w in re.findall(r"[^\W\d_]{2,}", (title+" "+desc).lower())
                    if w not in ENGLISH_STOP_WORDS)
    stamp = entry.get("published_parsed") or entry.get("updated_parsed")
    date = datetime.fromtimestamp(calendar.timegm(stamp), timezone.utc).isoformat() if stamp else ""
    media = entry.get("media_thumbnail", []) + entry.get("media_content", []) + entry.enclosures
    image = next((m["url"] if "url" in m else m["href"] for m in media
                  if m.get("type", "image").startswith("image")
                  and valid(m.get("url", m.get("href", "")))), "")
    return dict(id=hashlib.sha256(url.encode()).hexdigest(), title=title, description=desc,
                url=url, source=source, date=date, image=image, keywords=[w for w, _ in words.most_common(7)],
                section=hint, hint="World" if hint == "India" else hint,
                category=categorize(words, "World" if hint == "India" else hint))


def fetch(feed):
    source, url, hint = feed
    rows = []
    try:
        response = requests.get(url, timeout=(3, 6))
        response.raise_for_status()
        entries = feedparser.parse(response.content).entries
    except Exception:
        return rows
    for entry in entries[:24]:
        try:
            row = process(entry, source, hint)
            if row:
                rows.append(row)
        except (ValueError, TypeError, AttributeError, OverflowError, KeyError):
            continue
    return rows


def unique(rows):
    seen = set()
    for row in sorted(rows, key=lambda r: r["date"], reverse=True):
        keys = {row["url"].split("?")[0], re.sub(r"\W", "", row["title"].lower())}
        if not seen.intersection(keys):
            seen.update(keys)
            yield row


class Collection(list):
    """Keep collection counts alongside the articles for live reporting."""

def collect():
    with ThreadPoolExecutor(len(FEEDS)) as pool:
        batches = list(pool.map(fetch, FEEDS))
    raw = [r for batch in batches for r in batch]
    result = Collection(unique(raw))
    result.duplicates = len(raw) - len(result)
    result.responding = sum(bool(b) for b in batches)
    return result


def load(use_export=False):
    export = DATA / "hadoop.json"
    if use_export and export.exists():
        return json.loads(export.read_text(encoding="utf8")), "Hadoop export · Java MapReduce snapshot"
    rows = collect()
    if rows:
        return rows, "Python · RSS"
    return json.loads((DATA / "sample.json").read_text(encoding="utf8")), "Python · Offline archive"


if __name__ == "__main__":
    rows = collect()
    print(Counter(r["source"] for r in rows))
    archive = [r for r in rows if r["source"] == "NASA"]
    if archive:
        (DATA / "sample.json").write_text(json.dumps(archive, indent=2), encoding="utf8")
