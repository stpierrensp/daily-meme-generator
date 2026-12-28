"""Generate today's news memes: one per category (Tech, US/Canada, AI, Funny, Relationships, Gym).

Usage:
    python -m memegen                    # generate today's memes (skips if they exist)
    python -m memegen --force            # regenerate all of today's memes
    python -m memegen --category ai      # regenerate just one category for today
    python -m memegen --dry-run          # no Claude call; placeholder captions to test rendering
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from .news import CATEGORIES, fetch_headlines
from .pages import build_pages
from .render import render_meme
from .templates import download_template, fetch_templates

SITE_DIR = Path("docs")
MEME_DIR = SITE_DIR / "memes"
INDEX_FILE = SITE_DIR / "memes.json"
TEMPLATE_COOLDOWN_DAYS = 7  # don't reuse a template image within this many days
HEADLINE_MEMORY_DAYS = 7    # don't reuse a story within this many days


def load_index() -> list[dict]:
    """Index is a list of days, newest first: [{"date": ..., "memes": [...]}, ...]."""
    if not INDEX_FILE.exists():
        return []
    return json.loads(INDEX_FILE.read_text())


def save_index(days: list[dict]) -> None:
    order = list(CATEGORIES)
    for day in days:
        day["memes"].sort(key=lambda m: order.index(m["category"]) if m["category"] in order else 99)
    days.sort(key=lambda d: d["date"], reverse=True)
    INDEX_FILE.write_text(json.dumps(days, indent=2, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate memes from today's news.")
    parser.add_argument("--force", action="store_true", help="regenerate today's memes")
    parser.add_argument("--category", choices=list(CATEGORIES), help="regenerate one category")
    parser.add_argument("--dry-run", action="store_true", help="skip Claude; placeholder text")
    parser.add_argument("--date", help="override date (YYYY-MM-DD)")
    args = parser.parse_args()

    date = args.date or dt.datetime.now(dt.timezone.utc).date().isoformat()
    days = load_index()
    today = next((d for d in days if d["date"] == date), None)
    have = {m["category"] for m in today["memes"]} if today else set()

    if args.category:
        categories = [args.category]
    elif args.force:
        categories = list(CATEGORIES)
    else:
        categories = [c for c in CATEGORIES if c not in have]
    if not categories:
        print(f"All memes for {date} already exist. Use --force or --category to redo.")
        return

    # Memes we're keeping today, plus recent days, determine what to avoid.
    keep_today = [m for m in (today["memes"] if today else []) if m["category"] not in categories]
    recent_days = [d for d in days if d["date"] != date][:TEMPLATE_COOLDOWN_DAYS]
    recent_memes = keep_today + [m for d in recent_days for m in d["memes"]]
    avoid_template_names = {m["template"] for m in recent_memes}
    avoid_titles = [m["headline"] for m in keep_today] + [
        m["headline"] for d in recent_days[:HEADLINE_MEMORY_DAYS] for m in d["memes"]]

    print("Fetching headlines...")
    headlines_by_cat = {}
    for c in categories:
        headlines_by_cat[c] = fetch_headlines(c)
        print(f"  {CATEGORIES[c]['label']}: {len(headlines_by_cat[c])}")

    print("Fetching templates...")
    all_templates = fetch_templates()
    templates = [t for t in all_templates if t.name not in avoid_template_names]
    # Never let the cooldown starve the pool; fall back to everything not used today.
    if len(templates) < 3 * len(categories):
        today_names = {m["template"] for m in keep_today}
        templates = [t for t in all_templates if t.name not in today_names]
    print(f"  {len(templates)} available (of {len(all_templates)}; recent ones excluded)")

    if args.dry_run:
        from .captions import MemePlan

        plans = [
            MemePlan(c, headlines_by_cat[c][0], templates[i], f"{CATEGORIES[c]['label']} news today",
                     "Everything is fine", "Dry-run test meme", "Test post.", ["#test"])
            for i, c in enumerate(categories)
        ]
    else:
        from .captions import plan_memes

        print(f"Asking Claude for {len(categories)} meme(s)...")
        plans = plan_memes(headlines_by_cat, templates, avoid_titles=avoid_titles)

    new_memes = []
    for plan in plans:
        suffix = "-dryrun" if args.dry_run else ""
        out_path = MEME_DIR / f"{date}-{plan.category}{suffix}.jpg"
        render_meme(download_template(plan.template), plan.caption_top, plan.caption_bottom, out_path)
        meme = {
            "category": plan.category,
            "category_label": CATEGORIES[plan.category]["label"],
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
        new_memes.append(meme)
        print(f"\n[{meme['category_label']}] {out_path}")
        print(f"  Headline: {meme['headline']} ({meme['source']})")
        print(f"  Template: {meme['template']}")
        print(f"  Top:      {meme['caption_top']}")
        print(f"  Bottom:   {meme['caption_bottom']}")
        print(f"  Post:     {meme['social_post']} {' '.join(meme['hashtags'])}")

    if args.dry_run:
        print("\n(dry run: gallery index not updated)")
        return
    days = [d for d in days if d["date"] != date]
    days.append({"date": date, "memes": keep_today + new_memes})
    save_index(days)
    build_pages(days)


if __name__ == "__main__":
    main()
