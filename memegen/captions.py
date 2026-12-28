"""Use Claude to pick a headline per category, choose distinct templates, and write captions."""

from __future__ import annotations

import json
from dataclasses import dataclass

import anthropic

from .news import CATEGORIES, Headline
from .templates import Template

MODEL = "claude-opus-5-5"

SYSTEM_PROMPT = """You are a meme writer with a dark, dry, gallows sense of humor. Each day you \
turn current news into memes that people share on social media.

The humor:
- Go dark: cynicism about tech companies and billionaires, corporate dystopia, AI coming for \
everyone's job, bureaucratic absurdity, late-stage capitalism, existential dread, the slow \
collapse of everything, "this is fine" energy. Deadpan beats wacky.
- Punch up, not down. Institutions, the powerful, the absurd system, and our own collective \
doom are fair game.
- Hard lines, because these get posted publicly: never make real victims of deaths, violence, \
disasters, abuse, or serious illness the punchline; skip those stories entirely. No jokes \
targeting people for race, religion, gender, sexuality, or disability. Political stories are \
fine if the joke is about the situation, not cheap partisan mockery.
- Relationship memes: dating apps, mixed signals, and the everyday chaos between partners are \
fair game, as long as it's relatable to both sides and doesn't put down men or women as a group.

Writing each meme:
- Pick the most meme-able headline in its category.
- Pick the template whose well-known format best fits the joke, and use the format's usual \
meaning (e.g. Drake = rejecting one thing, preferring another).
- caption_top and caption_bottom fill the template's first and second text slots. Keep each \
under about 60 characters. Plain text, no emoji.
- The joke should land for someone who only skimmed the headline.
- Every meme must use a different template.

Also write a social post for each: one or two short sentences in the same dark voice, plus 2-4 \
relevant hashtags."""

MEME_SCHEMA_PROPS = {
    "headline_index": {"type": "integer", "description": "Index within this category's list"},
    "caption_top": {"type": "string"},
    "caption_bottom": {"type": "string"},
    "alt_text": {"type": "string", "description": "Accessible image description"},
    "social_post": {"type": "string"},
    "hashtags": {"type": "array", "items": {"type": "string"}},
}


@dataclass
class MemePlan:
    category: str
    headline: Headline
    template: Template
    caption_top: str
    caption_bottom: str
    alt_text: str
    social_post: str
    hashtags: list[str]


def _schema(categories: list[str], template_ids: list[str]) -> dict:
    meme = {
        "type": "object",
        "properties": {**MEME_SCHEMA_PROPS, "template_id": {"type": "string", "enum": template_ids}},
        "required": [*MEME_SCHEMA_PROPS, "template_id"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {c: meme for c in categories},
        "required": categories,
        "additionalProperties": False,
    }


def _ask(client: anthropic.Anthropic, messages: list[dict], schema: dict):
    # Streamed so long generations don't hit HTTP timeouts; we only need the final message.
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=32000,
        thinking={"type": "adaptive"},
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": schema}},
        # If a safety classifier declines, retry on a fallback model in the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM_PROMPT,
        messages=messages,
    ) as stream:
        response = stream.get_final_message()
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined to write memes for today's headlines.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Claude's response was cut off (max_tokens).")
    text = next(b.text for b in response.content if b.type == "text")
    return response, json.loads(text)


def plan_memes(
    headlines_by_cat: dict[str, list[Headline]],
    templates: list[Template],
    avoid_titles: list[str] | None = None,
) -> list[MemePlan]:
    """One Claude call that writes one meme per category, each with a different template."""
    client = anthropic.Anthropic()
    categories = list(headlines_by_cat)
    by_id = {t.id: t for t in templates}

    sections = []
    for cat, headlines in headlines_by_cat.items():
        lines = "\n".join(f"  [{i}] ({h.source}) {h.title} — {h.summary}"
                          for i, h in enumerate(headlines))
        sections.append(f"## {cat} ({CATEGORIES[cat]['label']})\n{lines}")
    template_lines = "\n".join(f"- id={t.id}: {t.name}" for t in templates)
    avoid = ""
    if avoid_titles:
        avoid = "\n\nAlready used recently (pick different stories):\n" + "\n".join(
            f"- {t}" for t in avoid_titles)

    user_msg = (
        "Today's headlines by category:\n\n" + "\n\n".join(sections)
        + f"\n\nAvailable two-caption templates:\n{template_lines}{avoid}\n\n"
        + f"Write one meme for each category ({', '.join(categories)}). "
        + "Each must use a different template."
    )
    messages = [{"role": "user", "content": user_msg}]
    schema = _schema(categories, list(by_id))

    for attempt in range(2):
        response, data = _ask(client, messages, schema)
        problems = []
        used = [data[c]["template_id"] for c in categories]
        if len(set(used)) != len(used):
            problems.append(f"Templates were reused ({used}); every meme needs a different one.")
        for c in categories:
            if not 0 <= data[c]["headline_index"] < len(headlines_by_cat[c]):
                problems.append(f"{c}: headline_index {data[c]['headline_index']} is out of range.")
        if not problems:
            break
        if attempt == 1:
            raise RuntimeError("Claude's memes failed validation: " + " ".join(problems))
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": "Please fix: " + " ".join(problems)},
        ]

    return [
        MemePlan(
            category=c,
            headline=headlines_by_cat[c][data[c]["headline_index"]],
            template=by_id[data[c]["template_id"]],
            caption_top=data[c]["caption_top"],
            caption_bottom=data[c]["caption_bottom"],
            alt_text=data[c]["alt_text"],
            social_post=data[c]["social_post"],
            hashtags=data[c]["hashtags"],
        )
        for c in categories
    ]
