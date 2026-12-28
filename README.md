# Daily Meme Generator

Turns current news into **6 dark-humor memes every day**, one per category, so you can
pick your favorite to share:

| Category | Sources |
|---|---|
| Tech | Ars Technica, TechCrunch, The Verge |
| US/Canada News | NYT U.S., NPR, CBC, Global News |
| AI | Ars Technica AI, TechCrunch AI, The Verge AI, Wired AI |
| Funny | UPI Odd News, Sky News Strange |
| Relationships | Guardian Relationships, Guardian Dating, Psychology Today |
| Gym | Muscle & Fitness, Breaking Muscle, Guardian Fitness |

1. Pulls headlines for each category from public RSS/Atom feeds.
2. Claude picks the most meme-able story per category, chooses a different Imgflip template
   for each (templates used in the past 7 days are skipped), and writes captions plus a
   social post with hashtags. Dark humor, but real victims of tragedies are never the joke.
3. Pillow draws the captions onto the template.
4. A GitHub Action runs daily, commits the meme to `docs/`, and GitHub Pages shows it in
   a gallery with **Share**, **Download**, and **Copy post text** buttons.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...      # from console.anthropic.com
.venv/bin/python -m memegen                  # today's memes   -> docs/memes/YYYY-MM-DD-<category>.jpg
.venv/bin/python -m memegen --force          # regenerate all 4
.venv/bin/python -m memegen --category ai    # regenerate one (tech, us_ca, ai, funny, relationships, gym)
.venv/bin/python -m memegen --dry-run    # test rendering without calling Claude
```

Preview the gallery: `python3 -m http.server -d docs 8000` then open http://localhost:8000

## Daily automation

- Workflow: `.github/workflows/daily-meme.yml` (runs 13:00 UTC; edit the cron to change).
- Requires repo secret `ANTHROPIC_API_KEY`.
- Run it on demand from the **Actions** tab -> *Daily memes* -> *Run workflow*; tick
  *email only* to resend the email, pick a
  category to regenerate just that one, or tick *force* to redo all of them.

## Email notification

After new memes are published, the workflow emails them to you (images inline and attached,
with post text ready to paste). Add these repo secrets (Settings -> Secrets and variables ->
Actions):

| Secret | Value |
|---|---|
| `EMAIL_TO` | where to send (your personal email) |
| `SMTP_USER` | the Gmail address that sends it |
| `SMTP_PASSWORD` | a Gmail **app password** (myaccount.google.com/apppasswords; needs 2-Step Verification) |
| `SMTP_HOST` / `SMTP_PORT` | optional; defaults `smtp.gmail.com` / `465` |

Each meme in the email has a **Share this meme** button that opens its share page
(`docs/m/<date>-<category>.html`). One tap there opens the phone's share sheet with the
image and caption attached (the caption is also copied, since some apps like Instagram drop
it). A **Share to Instagram** button shares just the image (Instagram ignores text) and
copies the caption to paste. Quick links start a post on X, Facebook, LinkedIn, Reddit or WhatsApp; those show the
meme as a large link preview.

If the secrets aren't set, the email step is skipped and the memes are still published.
Preview locally: `.venv/bin/python -m memegen.notify --preview out.eml`

## Customize

- Categories and news sources: `CATEGORIES` in `memegen/news.py`
- Humor style and content rules: `SYSTEM_PROMPT` in `memegen/captions.py`
- Font: drop a TTF at `assets/fonts/Anton-Regular.ttf` (or edit `FONT_CANDIDATES` in `memegen/render.py`)
