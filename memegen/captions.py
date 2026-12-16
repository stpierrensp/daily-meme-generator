"""Use Claude to pick a meme-able headline, choose a template, and write captions."""

from __future__ import annotations

import json
from dataclasses import dataclass

import anthropic

from .news import Headline
from .templates import Template

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are a witty, good-natured meme writer. Each day you turn one current \
news story into a single meme that people would happily share on social media.

Picking the story:
- Choose the headline with the most relatable, absurd, or ironic angle.
- Skip stories about deaths, violence, disasters, abuse, terrorism, war casualties, or \
serious illness. Never make victims the joke.
- Political stories are fine if the humor is about the situation and would land with \
people across the spectrum, not partisan mockery.

Writing the meme:
- Pick the template whose well-known format best fits the joke. Use the template's usual \
meaning (e.g. Drake = rejecting one thing, preferring another).
- caption_top and caption_bottom go in the template's two text slots (first slot, second \
slot). Keep each one short: under about 60 characters. Plain text, no emoji.
- The joke should make sense to someone who skimmed the headline.

Also write a social post: one or two short sentences, plus 2-4 relevant hashtags."""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "headline_index": {"type": "integer", "description": "Index of the chosen headline"},
        "template_id": {"type": "string"},
        "caption_top": {"type": "string"},
        "caption_bottom": {"type": "string"},
        "alt_text": {"type": "string", "description": "Accessible image description"},
        "social_post": {"type": "string"},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "headline_index",
        "template_id",
        "caption_top",
        "caption_bottom",
        "alt_text",
        "social_post",
        "hashtags",
    ],
    "additionalProperties": False,
}


@dataclass
class MemePlan:
    headline: Headline
    template: Template
    caption_top: str
    caption_bottom: str
    alt_text: str
    social_post: str
    hashtags: list[str]


def plan_meme(
    headlines: list[Headline],
    templates: list[Template],
    avoid_titles: list[str] | None = None,
) -> MemePlan:
    client = anthropic.Anthropic()

    headline_lines = "\n".join(
        f"[{i}] ({h.source}) {h.title} — {h.summary}" for i, h in enumerate(headlines)
    )
    template_lines = "\n".join(f"- id={t.id}: {t.name}" for t in templates)
    avoid = ""
    if avoid_titles:
        avoid = "\n\nAlready used recently (pick something different):\n" + "\n".join(
            f"- {t}" for t in avoid_titles
        )

    user_msg = (
        f"Today's headlines:\n{headline_lines}\n\n"
        f"Available two-caption templates:\n{template_lines}{avoid}\n\n"
        "Make today's meme."
    )

    response = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        thinking={"type": "adaptive"},
        output_config={
            "effort": "medium",
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
        # If a safety classifier declines, retry on a fallback model in the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_msg}],
    )

    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined to write a meme for today's headlines.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Claude's response was cut off (max_tokens).")

    text = next(b.text for b in response.content if b.type == "text")
    data = json.loads(text)

    idx = data["headline_index"]
    if not 0 <= idx < len(headlines):
        raise RuntimeError(f"Claude returned an invalid headline index: {idx}")
    by_id = {t.id: t for t in templates}
    template = by_id.get(str(data["template_id"]))
    if template is None:
        raise RuntimeError(f"Claude returned an unknown template id: {data['template_id']}")

    return MemePlan(
        headline=headlines[idx],
        template=template,
        caption_top=data["caption_top"],
        caption_bottom=data["caption_bottom"],
        alt_text=data["alt_text"],
        social_post=data["social_post"],
        hashtags=data["hashtags"],
    )
