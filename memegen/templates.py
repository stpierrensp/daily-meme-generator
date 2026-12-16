"""Meme templates from Imgflip's public template list (no account needed)."""

from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .news import USER_AGENT

IMGFLIP_URL = "https://api.imgflip.com/get_memes"
CACHE_DIR = Path(".cache/templates")


@dataclass
class Template:
    id: str
    name: str
    url: str
    box_count: int


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()


def fetch_templates(max_templates: int = 60) -> list[Template]:
    """Return popular two-caption templates (classic top text / bottom text)."""
    data = json.loads(_get(IMGFLIP_URL))
    if not data.get("success"):
        raise RuntimeError("Imgflip template list request failed")
    templates = [
        Template(str(m["id"]), m["name"], m["url"], int(m["box_count"]))
        for m in data["data"]["memes"]
        if int(m["box_count"]) == 2
    ]
    return templates[:max_templates]


def download_template(t: Template) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(t.url).suffix or ".jpg"
    path = CACHE_DIR / f"{t.id}{suffix}"
    if not path.exists():
        path.write_bytes(_get(t.url))
    return path
