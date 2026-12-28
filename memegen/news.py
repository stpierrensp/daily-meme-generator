"""Fetch recent headlines from public RSS/Atom feeds, grouped by meme category."""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

ATOM = "{http://www.w3.org/2005/Atom}"

# One meme is generated per category each day. Keys are stable ids used in file names.
CATEGORIES: dict[str, dict] = {
    "tech": {
        "label": "Tech",
        "feeds": {
            "Ars Technica": "https://feeds.arstechnica.com/arstechnica/technology-lab",
            "TechCrunch": "https://techcrunch.com/feed/",
            "The Verge": "https://www.theverge.com/rss/index.xml",
        },
    },
    "us_ca": {
        "label": "US/Canada News",
        "feeds": {
            "NYT U.S.": "https://rss.nytimes.com/services/xml/rss/nyt/US.xml",
            "NPR": "https://feeds.npr.org/1003/rss.xml",
            "CBC": "https://www.cbc.ca/webfeed/rss/rss-topstories",
            "Global News": "https://globalnews.ca/feed/",
        },
    },
    "ai": {
        "label": "AI",
        "feeds": {
            "Ars Technica AI": "https://arstechnica.com/ai/feed/",
            "TechCrunch AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
            "The Verge AI": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
            "Wired AI": "https://www.wired.com/feed/tag/ai/latest/rss",
        },
    },
    "funny": {
        "label": "Funny",
        "feeds": {
            "UPI Odd News": "https://rss.upi.com/news/odd_news.rss",
            "Sky News Strange": "https://feeds.skynews.com/feeds/rss/strange.xml",
        },
    },
    "relationships": {
        "label": "Relationships",
        "feeds": {
            "Guardian Relationships": "https://www.theguardian.com/lifeandstyle/relationships/rss",
            "Guardian Dating": "https://www.theguardian.com/lifeandstyle/dating/rss",
            "Psychology Today": "https://www.psychologytoday.com/us/front/feed",
        },
    },
    "gym": {
        "label": "Gym",
        "feeds": {
            "Muscle & Fitness": "https://www.muscleandfitness.com/feed/",
            "Breaking Muscle": "https://breakingmuscle.com/feed/",
            "Guardian Fitness": "https://www.theguardian.com/lifeandstyle/fitness/rss",
        },
    },
}

USER_AGENT = "daily-meme-generator/1.0"


@dataclass
class Headline:
    source: str
    title: str
    summary: str
    link: str


def _text(el: ET.Element | None) -> str:
    return (el.text or "").strip() if el is not None else ""


def _clean(summary: str) -> str:
    # Feeds often put HTML in descriptions; we only need a short plain-text hint.
    if "<" in summary:
        summary = summary.split("<", 1)[0]
    return summary.strip()[:280]


def fetch_feed(source: str, url: str, limit: int = 10) -> list[Headline]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read())

    out: list[Headline] = []
    items = root.findall(".//item")
    if items:  # RSS
        for item in items[:limit]:
            title = _text(item.find("title"))
            if title:
                out.append(Headline(source, title, _clean(_text(item.find("description"))),
                                    _text(item.find("link"))))
    else:  # Atom
        for entry in root.findall(f".//{ATOM}entry")[:limit]:
            title = _text(entry.find(f"{ATOM}title"))
            if not title:
                continue
            # Note: Elements without children are falsy, so compare to None explicitly.
            link_el = entry.find(f"{ATOM}link[@rel='alternate']")
            if link_el is None:
                link_el = entry.find(f"{ATOM}link")
            link = link_el.get("href", "") if link_el is not None else ""
            summary = _text(entry.find(f"{ATOM}summary")) or _text(entry.find(f"{ATOM}content"))
            out.append(Headline(source, title, _clean(summary), link))
    return out


def fetch_headlines(category: str, per_feed: int = 10) -> list[Headline]:
    headlines: list[Headline] = []
    seen: set[str] = set()
    for source, url in CATEGORIES[category]["feeds"].items():
        try:
            for h in fetch_feed(source, url, per_feed):
                if h.title.lower() not in seen:  # same story syndicated twice
                    seen.add(h.title.lower())
                    headlines.append(h)
        except Exception as exc:  # one broken feed shouldn't stop the run
            print(f"warning: could not read {source}: {exc}")
    if not headlines:
        raise RuntimeError(f"No headlines could be fetched for category {category!r}.")
    return headlines
