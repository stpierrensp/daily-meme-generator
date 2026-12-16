"""Email the day's memes (inline + attached) with ready-to-paste post text.

Configuration comes from environment variables (set as GitHub repo secrets):
    EMAIL_TO        recipient address (your personal email)
    SMTP_USER       account used to send (e.g. you@gmail.com)
    SMTP_PASSWORD   that account's app password
    SMTP_HOST       optional, default smtp.gmail.com
    SMTP_PORT       optional, default 465 (SSL); use 587 for STARTTLS

Usage:
    python -m memegen.notify                 # email the latest day's memes
    python -m memegen.notify --date 2026-12-16
    python -m memegen.notify --preview out.eml   # write the email to a file instead of sending
"""

from __future__ import annotations

import argparse
import html
import json
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

from .pages import SITE_URL as GALLERY_URL
from .pages import page_url, post_text, share_links

SITE_DIR = Path("docs")
INDEX_FILE = SITE_DIR / "memes.json"


def build_email(day: dict, sender: str, recipient: str) -> EmailMessage:
    memes = day["memes"]
    date = day["date"]

    msg = EmailMessage()
    msg["Subject"] = f"Your {len(memes)} memes for {date} are ready"
    msg["From"] = sender
    msg["To"] = recipient

    # Plain-text fallback, also handy for copy/paste in basic mail apps.
    lines = [f"Your memes for {date} are ready. Gallery: {GALLERY_URL}", ""]
    for m in memes:
        lines += [
            f"=== {m['category_label']} ===",
            f"Based on: {m['headline']} ({m['source']}) {m['link']}",
            "",
            post_text(m),
            "",
            f"Share: {page_url(date, m)}",
            "",
        ]
    lines.append("Images are attached.")
    msg.set_content("\n".join(lines))

    cids = [make_msgid(domain="memes.local") for _ in memes]
    cards = []
    for m, cid in zip(memes, cids):
        e = html.escape
        cards.append(f"""
      <tr><td style="padding:0 0 32px">
        <div style="font:700 12px/1 system-ui,sans-serif;letter-spacing:.05em;text-transform:uppercase;
                    color:#4f8cff;margin:0 0 8px">{e(m['category_label'])}</div>
        <img src="cid:{cid[1:-1]}" alt="{e(m.get('alt_text', m['headline']))}"
             style="width:100%;max-width:560px;height:auto;border-radius:10px;display:block">
        <div style="font:13px/1.4 system-ui,sans-serif;color:#666;margin:10px 0 8px">
          Based on: <a href="{e(m['link'])}" style="color:#666">{e(m['headline'])}</a> ({e(m['source'])})
        </div>
        <div style="font:15px/1.45 system-ui,sans-serif;color:#111;background:#f1f3f6;border-radius:8px;
                    padding:12px 14px;white-space:pre-wrap">{e(post_text(m))}</div>
        <a href="{e(page_url(date, m))}"
           style="display:block;margin:12px 0 0;padding:14px 18px;border-radius:10px;background:#4f8cff;
                  color:#ffffff;text-align:center;text-decoration:none;font:700 16px/1.2 system-ui,sans-serif">
          Share this meme (image + caption)</a>
        <div style="font:13px/1.4 system-ui,sans-serif;color:#666;text-align:center;margin:10px 0 0">
          Quick post: {" &middot; ".join(
              f'<a href="{e(href)}" style="color:#4f8cff;text-decoration:none">{e(name)}</a>'
              for name, href in {"Instagram": page_url(date, m) + "#instagram",
                                 **share_links(date, m)}.items())}
        </div>
      </td></tr>""")

    msg.add_alternative(f"""<!doctype html>
<html><body style="margin:0;padding:24px 12px;background:#ffffff">
  <table role="presentation" width="100%" style="max-width:560px;margin:0 auto;border-collapse:collapse">
    <tr><td style="padding:0 0 20px">
      <h1 style="font:700 22px/1.2 system-ui,sans-serif;margin:0 0 6px;color:#111">Today's memes are ready</h1>
      <p style="font:14px/1.4 system-ui,sans-serif;margin:0;color:#555">
        Pick your favorite and tap <b>Share this meme</b> to send the image and caption to any app
        on your phone. Or tap a network under it to start a post with the caption filled in.
        All memes: <a href="{GALLERY_URL}" style="color:#4f8cff">gallery</a>.
      </p>
    </td></tr>
    {''.join(cards)}
  </table>
</body></html>""", subtype="html")

    html_part = msg.get_payload()[1]
    for m, cid in zip(memes, cids):
        path = SITE_DIR / m["image"]
        html_part.add_related(
            path.read_bytes(),
            maintype="image",
            subtype="jpeg",
            cid=cid,
            filename=f"meme-{date}-{m['category']}.jpg",
            disposition="inline",
        )
    return msg


def send(msg: EmailMessage, host: str, port: int, user: str, password: str) -> None:
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=60) as s:
            s.login(user, password)
            s.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=60) as s:
            s.starttls(context=context)
            s.login(user, password)
            s.send_message(msg)


def main() -> None:
    parser = argparse.ArgumentParser(description="Email the day's memes.")
    parser.add_argument("--date", help="which day to send (default: latest)")
    parser.add_argument("--preview", help="write the email to this .eml file instead of sending")
    args = parser.parse_args()

    days = json.loads(INDEX_FILE.read_text()) if INDEX_FILE.exists() else []
    day = next((d for d in days if d["date"] == args.date), None) if args.date else (days[0] if days else None)
    if not day:
        sys.exit("No memes found to send.")

    recipient = os.environ.get("EMAIL_TO", "")
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")

    if args.preview:
        msg = build_email(day, user or "sender@example.com", recipient or "you@example.com")
        Path(args.preview).write_bytes(bytes(msg))
        print(f"Wrote {args.preview}")
        return

    if not (recipient and user and password):
        # Don't fail the daily job just because email isn't configured yet.
        print("Email not configured (EMAIL_TO / SMTP_USER / SMTP_PASSWORD); skipping notification.")
        return

    host = os.environ.get("SMTP_HOST") or "smtp.gmail.com"
    port = int(os.environ.get("SMTP_PORT") or 465)
    send(build_email(day, user, recipient), host, port, user, password)
    print(f"Emailed {len(day['memes'])} memes for {day['date']}.")


if __name__ == "__main__":
    main()
