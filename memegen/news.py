"""Fetch recent headlines from public RSS feeds (no API key required)."""

from __future__ import annotations

import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

FEEDS = {
    "BBC News": "https://feeds.bbci.co.uk/news/rss.xml",
    "NPR": "https://feeds.npr.org/1001/rss.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
    "NYT": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
}

USER_AGENT = "daily-meme-generator/1.0 (+https://github.com)"


@dataclass
class Headline:
    source: str
    title: str
    summary: str
    link: str


def _text(el: ET.Element | None) -> str:
    return (el.text or "").strip() if el is not None else ""


def fetch_feed(source: str, url: str, limit: int = 12) -> list[Headline]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read())
    items = root.findall(".//item")[:limit]
    out = []
    for item in items:
        title = _text(item.find("title"))
        if not title:
            continue
        summary = _text(item.find("description"))
        # Strip any HTML tags in the summary crudely; we only need a hint.
        if "<" in summary:
            summary = summary.split("<", 1)[0]
        out.append(Headline(source, title, summary[:280], _text(item.find("link"))))
    return out


def fetch_headlines(per_feed: int = 12) -> list[Headline]:
    headlines: list[Headline] = []
    for source, url in FEEDS.items():
        try:
            headlines.extend(fetch_feed(source, url, per_feed))
        except Exception as exc:  # one broken feed shouldn't stop the run
            print(f"warning: could not read {source}: {exc}")
    if not headlines:
        raise RuntimeError("No headlines could be fetched from any feed.")
    return headlines
