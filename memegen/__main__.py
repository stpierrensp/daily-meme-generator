"""Generate today's news meme.

Usage:
    python -m memegen              # generate today's meme (skips if it already exists)
    python -m memegen --force      # regenerate today's meme
    python -m memegen --dry-run    # no Claude call; placeholder captions to test rendering
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from .news import fetch_headlines
from .render import render_meme
from .templates import download_template, fetch_templates

SITE_DIR = Path("docs")
MEME_DIR = SITE_DIR / "memes"
INDEX_FILE = SITE_DIR / "memes.json"


def load_index() -> list[dict]:
    if INDEX_FILE.exists():
        return json.loads(INDEX_FILE.read_text())
    return []


def save_index(entries: list[dict]) -> None:
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    INDEX_FILE.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a meme from today's news.")
    parser.add_argument("--force", action="store_true", help="overwrite today's meme")
    parser.add_argument("--dry-run", action="store_true", help="skip Claude; placeholder text")
    parser.add_argument("--date", help="override date (YYYY-MM-DD)")
    args = parser.parse_args()

    date = args.date or dt.datetime.now(dt.timezone.utc).date().isoformat()
    entries = load_index()
    existing = next((e for e in entries if e["date"] == date), None)
    if existing and not args.force:
        print(f"Meme for {date} already exists ({existing['image']}). Use --force to redo.")
        return

    print("Fetching headlines...")
    headlines = fetch_headlines()
    print(f"  {len(headlines)} headlines")
    print("Fetching templates...")
    templates = fetch_templates()
    print(f"  {len(templates)} templates")

    if args.dry_run:
        from .captions import MemePlan

        plan = MemePlan(
            headline=headlines[0],
            template=templates[0],
            caption_top="When you build a meme generator",
            caption_bottom="And it actually works on the first try",
            alt_text="Dry-run test meme",
            social_post="Test post from a dry run.",
            hashtags=["#test"],
        )
    else:
        from .captions import plan_meme

        recent = [e["headline"] for e in entries[:14]]
        print("Asking Claude for today's meme...")
        plan = plan_meme(headlines, templates, avoid_titles=recent)

    template_path = download_template(plan.template)
    suffix = "-dryrun" if args.dry_run else ""
    out_path = MEME_DIR / f"{date}{suffix}.jpg"
    render_meme(template_path, plan.caption_top, plan.caption_bottom, out_path)

    entry = {
        "date": date,
        "image": str(out_path.relative_to(SITE_DIR)),
        "headline": plan.headline.title,
        "source": plan.headline.source,
        "link": plan.headline.link,
        "template": plan.template.name,
        "caption_top": plan.caption_top,
        "caption_bottom": plan.caption_bottom,
        "alt_text": plan.alt_text,
        "social_post": plan.social_post,
        "hashtags": plan.hashtags,
    }

    print(f"\nSaved {out_path}")
    print(f"  Headline: {entry['headline']} ({entry['source']})")
    print(f"  Template: {entry['template']}")
    print(f"  Top:      {entry['caption_top']}")
    print(f"  Bottom:   {entry['caption_bottom']}")
    print(f"  Post:     {entry['social_post']} {' '.join(entry['hashtags'])}")

    if args.dry_run:
        print("(dry run: gallery index not updated)")
        return
    entries = [e for e in entries if e["date"] != date]
    entries.insert(0, entry)
    entries.sort(key=lambda e: e["date"], reverse=True)
    save_index(entries)


if __name__ == "__main__":
    main()
