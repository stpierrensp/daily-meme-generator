"""Static per-meme share pages (docs/m/<date>-<category>.html).

Each page has Open Graph / Twitter Card tags so links shared to X, Facebook, LinkedIn, etc.
show the meme as a large preview image, plus a Share button that opens the phone's native
share sheet with the image file and caption attached.
"""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
from urllib.parse import quote

SITE_URL = os.environ.get("SITE_URL", "https://stpierrensp.github.io/daily-meme-generator/")
SITE_DIR = Path("docs")
PAGES_DIR = SITE_DIR / "m"


def post_text(m: dict) -> str:
    return f"{m['social_post']}\n\n{' '.join(m.get('hashtags', []))}".strip()


def page_slug(date: str, m: dict) -> str:
    return f"{date}-{m['category']}"


def page_url(date: str, m: dict) -> str:
    return f"{SITE_URL}m/{page_slug(date, m)}.html"


def share_links(date: str, m: dict) -> dict[str, str]:
    """Prefilled 'compose a post' links for the major networks."""
    url = page_url(date, m)
    text = post_text(m)
    q = lambda s: quote(s, safe="")
    return {
        "X": f"https://x.com/intent/post?text={q(text)}&url={q(url)}",
        "Facebook": f"https://www.facebook.com/sharer/sharer.php?u={q(url)}",
        "LinkedIn": f"https://www.linkedin.com/sharing/share-offsite/?url={q(url)}",
        "Reddit": f"https://www.reddit.com/submit?url={q(url)}&title={q(m['social_post'])}",
        "WhatsApp": f"https://wa.me/?text={q(text + ' ' + url)}",
    }


PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:image" content="{image_abs}">
  <meta property="og:image:alt" content="{alt}">
  <meta property="og:url" content="{page_abs}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="{image_abs}">
  <meta name="twitter:image:alt" content="{alt}">
  <style>
    :root {{ color-scheme: light dark; --bg:#0f1115; --card:#1a1d24; --fg:#e8e8ea; --muted:#9aa0aa; --accent:#4f8cff; }}
    @media (prefers-color-scheme: light) {{ :root {{ --bg:#f5f6f8; --card:#fff; --fg:#1b1d22; --muted:#5d6370; }} }}
    * {{ box-sizing: border-box; }}
    body {{ margin:0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background:var(--bg); color:var(--fg); }}
    main {{ max-width: 560px; margin: 0 auto; padding: 16px; }}
    .card {{ background:var(--card); border-radius: 14px; overflow:hidden; box-shadow: 0 2px 10px rgba(0,0,0,.15); }}
    img {{ width:100%; display:block; }}
    .body {{ padding: 16px; }}
    .tag {{ display:inline-block; font-size:.75rem; font-weight:700; letter-spacing:.04em; text-transform:uppercase;
      padding: 3px 9px; border-radius: 999px; background: rgba(79,140,255,.18); color: var(--accent); }}
    .headline {{ margin: 8px 0 12px; font-size: .9rem; color: var(--muted); }}
    .headline a {{ color: inherit; }}
    .post {{ white-space: pre-wrap; background: rgba(127,127,127,.12); padding: 10px 12px; border-radius: 8px; }}
    .share {{ width:100%; margin-top: 14px; padding: 16px; font-size: 1.15rem; font-weight: 700; border:0; border-radius: 12px;
      background: var(--accent); color: #fff; cursor: pointer; }}
    .ig {{ width:100%; margin-top: 10px; padding: 14px; font-size: 1.05rem; font-weight: 700; border:0; border-radius: 12px;
      color:#fff; cursor:pointer; background: linear-gradient(45deg,#f58529,#dd2a7b 50%,#8134af 80%,#515bd4); }}
    .ig.highlight {{ outline: 3px solid #dd2a7b; outline-offset: 3px; }}
    .hint {{ text-align:center; color: var(--muted); font-size: .85rem; min-height: 1.2em; margin: 8px 0 0; }}
    .row {{ display:flex; gap:8px; flex-wrap:wrap; margin-top: 12px; }}
    .row a, .row button {{ flex: 1 1 auto; text-align:center; appearance:none; border:0; border-radius: 8px; padding: 10px 12px;
      font-size:.95rem; cursor:pointer; background: rgba(127,127,127,.2); color: var(--fg); text-decoration:none; }}
    .back {{ display:block; text-align:center; margin: 18px 0; color: var(--muted); }}
  </style>
</head>
<body>
<main>
  <article class="card">
    <img src="{image_rel}" alt="{alt}">
    <div class="body">
      <span class="tag">{label}</span>
      <div class="headline">Based on: <a href="{link}" target="_blank" rel="noopener">{headline}</a> ({source})</div>
      <div class="post" id="caption">{caption}</div>
      <button class="share" id="share">Share image + caption</button>
      <button class="ig" id="instagram">Share to Instagram</button>
      <p class="hint" id="hint"></p>
      <div class="row">
        <button id="copy">Copy caption</button>
        <a href="{image_rel}" download="{filename}">Download image</a>
      </div>
      <div class="row">{network_links}</div>
    </div>
  </article>
  <a class="back" href="../">See all memes</a>
</main>
<script>
  const caption = {caption_json};
  const hint = document.getElementById('hint');
  let file = null;
  // Fetch the image up front: Safari only opens the share sheet if share() is called
  // directly inside the tap, with no network wait in between.
  fetch({image_rel_json}).then(r => r.blob()).then(b => {{
    file = new File([b], {filename_json}, {{ type: b.type || 'image/jpeg' }});
  }}).catch(() => {{}});

  function copyCaption() {{
    return navigator.clipboard ? navigator.clipboard.writeText(caption).catch(() => {{}}) : Promise.resolve();
  }}

  document.getElementById('share').onclick = () => {{
    copyCaption();
    if (file && navigator.canShare && navigator.canShare({{ files: [file] }})) {{
      navigator.share({{ files: [file], text: caption }})
        .then(() => hint.textContent = 'Caption also copied, paste it if the app left it out.')
        .catch(e => {{ if (e.name !== 'AbortError') hint.textContent = 'Sharing failed. Use Download + Copy caption.'; }});
      hint.textContent = 'Caption copied, paste it if the app leaves it out.';
    }} else {{
      hint.textContent = 'Caption copied. This browser cannot share images directly: download the image, then paste the caption.';
    }}
  }};
  // Instagram has no web posting link. Its share option in the phone's share sheet takes the
  // image only and ignores text, so share just the file and copy the caption to paste.
  const igBtn = document.getElementById('instagram');
  igBtn.onclick = () => {{
    copyCaption();
    if (file && navigator.canShare && navigator.canShare({{ files: [file] }})) {{
      hint.textContent = 'Caption copied. Pick Instagram (Feed, Story or Message), then paste the caption.';
      navigator.share({{ files: [file] }}).catch(() => {{}});
    }} else {{
      // Desktop: download the image and open Instagram to create the post there.
      const a = document.createElement('a');
      a.href = {image_rel_json}; a.download = {filename_json}; a.click();
      window.open('https://www.instagram.com/', '_blank', 'noopener');
      hint.textContent = 'Image downloaded and caption copied. On Instagram, click Create (+), upload the image, then paste the caption.';
    }}
  }};
  if (location.hash === '#instagram') {{
    igBtn.classList.add('highlight');
    igBtn.scrollIntoView({{ block: 'center' }});
    hint.textContent = 'Tap "Share to Instagram", then choose Instagram.';
  }}

  document.getElementById('copy').onclick = () => copyCaption().then(() => hint.textContent = 'Caption copied.');
</script>
</body>
</html>
"""


def render_page(date: str, m: dict) -> str:
    e = html.escape
    caption = post_text(m)
    image_rel = f"../{m['image']}"
    filename = f"meme-{date}-{m['category']}.jpg"
    js = lambda v: json.dumps(v).replace("</", "<\\/")
    network_links = "".join(
        f'<a href="{e(href)}" target="_blank" rel="noopener">{e(name)}</a>'
        for name, href in share_links(date, m).items()
    )
    return PAGE_TEMPLATE.format(
        title=e(f"{m['category_label']} meme: {m['caption_top']} / {m['caption_bottom']}"),
        desc=e(m["social_post"]),
        image_abs=e(SITE_URL + m["image"]),
        image_rel=e(image_rel),
        page_abs=e(page_url(date, m)),
        alt=e(m.get("alt_text") or m["headline"]),
        label=e(m["category_label"]),
        link=e(m["link"]),
        headline=e(m["headline"]),
        source=e(m["source"]),
        caption=e(caption),
        filename=e(filename),
        network_links=network_links,
        caption_json=js(caption),
        image_rel_json=js(image_rel),
        filename_json=js(filename),
    )


def build_pages(days: list[dict]) -> None:
    """(Re)write a share page for every meme in the index."""
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    wanted = set()
    for day in days:
        for m in day["memes"]:
            path = PAGES_DIR / f"{page_slug(day['date'], m)}.html"
            wanted.add(path.name)
            path.write_text(render_page(day["date"], m))
    for old in PAGES_DIR.glob("*.html"):  # remove pages for memes that no longer exist
        if old.name not in wanted:
            old.unlink()


if __name__ == "__main__":
    build_pages(json.loads((SITE_DIR / "memes.json").read_text()))
    print(f"Wrote share pages to {PAGES_DIR}/")
