# Daily Meme Generator

Turns a current news headline into a shareable meme every day.

1. Pulls headlines from public RSS feeds (BBC, NPR, The Guardian, NYT, Ars Technica).
2. Claude picks the most meme-able (non-tragic) story, chooses a popular template from
   Imgflip's public list, and writes the captions plus a social post with hashtags.
3. Pillow draws the captions onto the template.
4. A GitHub Action runs daily, commits the meme to `docs/`, and GitHub Pages shows it in
   a gallery with **Share**, **Download**, and **Copy post text** buttons.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # from console.anthropic.com
.venv/bin/python -m memegen              # today's meme -> docs/memes/YYYY-MM-DD.jpg
.venv/bin/python -m memegen --force      # don't like it? regenerate
.venv/bin/python -m memegen --dry-run    # test rendering without calling Claude
```

Preview the gallery: `python3 -m http.server -d docs 8000` then open http://localhost:8000

## Daily automation

- Workflow: `.github/workflows/daily-meme.yml` (runs 13:00 UTC; edit the cron to change).
- Requires repo secret `ANTHROPIC_API_KEY`.
- Run it on demand from the **Actions** tab -> *Daily meme* -> *Run workflow*.

## Customize

- News sources: `FEEDS` in `memegen/news.py`
- Humor style and content rules: `SYSTEM_PROMPT` in `memegen/captions.py`
- Font: drop a TTF at `assets/fonts/Anton-Regular.ttf` (or edit `FONT_CANDIDATES` in `memegen/render.py`)
