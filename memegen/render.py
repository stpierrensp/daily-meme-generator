"""Draw classic meme text (white, black outline) onto a template image."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "assets/fonts/Anton-Regular.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Impact.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Impact.ttf",
    "C:/Windows/Fonts/impact.ttf",
]


def _font_path() -> str | None:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return p
    return None


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = _font_path()
    if path:
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _fit(draw, text: str, width: int, max_height: int):
    """Find the largest font size where the wrapped text fits the box."""
    size = max(int(width / 9), 18)
    while size >= 14:
        font = _load_font(size)
        lines = _wrap(draw, text, font, int(width * 0.92))
        line_h = int(size * 1.15)
        if line_h * len(lines) <= max_height and all(
            draw.textlength(l, font=font) <= width * 0.94 for l in lines
        ):
            return font, lines, line_h
        size -= 2
    font = _load_font(14)
    return font, _wrap(draw, text, font, int(width * 0.92)), 16


def _draw_block(draw, img_w: int, text: str, y_start: int, max_h: int, anchor_bottom: bool):
    if not text.strip():
        return
    font, lines, line_h = _fit(draw, text.upper(), img_w, max_h)
    total_h = line_h * len(lines)
    y = y_start + (max_h - total_h if anchor_bottom else 0)
    stroke = max(2, font.size // 14) if hasattr(font, "size") else 2
    for line in lines:
        w = draw.textlength(line, font=font)
        draw.text(
            ((img_w - w) / 2, y),
            line,
            font=font,
            fill="white",
            stroke_width=stroke,
            stroke_fill="black",
        )
        y += line_h


def render_meme(template_path: Path, top: str, bottom: str, out_path: Path) -> Path:
    img = Image.open(template_path).convert("RGB")
    # Normalize size so text scales consistently and files stay small.
    max_w = 900
    if img.width > max_w:
        img = img.resize((max_w, int(img.height * max_w / img.width)), Image.LANCZOS)
    draw = ImageDraw.Draw(img)
    w, h = img.size
    margin = int(h * 0.03)
    box_h = int(h * 0.28)
    _draw_block(draw, w, top, margin, box_h, anchor_bottom=False)
    _draw_block(draw, w, bottom, h - margin - box_h, box_h, anchor_bottom=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "JPEG", quality=88)
    return out_path
