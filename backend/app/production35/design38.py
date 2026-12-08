"""Original news graphics with native FFmpeg, no third-party imagery or metrics.

Only trusted filter expressions are returned; all editorial text goes to UTF-8
files with expansion=none. Layout uses conservative glyph widths and safe areas.
"""

from pathlib import Path
import math
import unicodedata
from .errors import ProductionError

VERSION = "news38-v1"


def glyph_units(c):
    c = unicodedata.normalize("NFD", c)[0]
    if c.isspace():
        return 0.4
    if c in "ilI.,!;:|'`":
        return 0.38
    if c in "WwMm@%&":
        return 1.08
    if ord(c) > 0x024F:
        return 1.2
    return 0.88 if c.isupper() else 0.74


def wrap(text, font_size, width=880, max_lines=None, balanced=False):
    text = " ".join(str(text).split())
    lines = []
    line = ""
    # Break long tokens safely; no text is evaluated as filter expressions.
    for word in text.split():
        if sum(map(glyph_units, word)) * font_size > width:
            chunks = []
            chunk = ""
            for char in word:
                if chunk and sum(map(glyph_units, chunk + char)) * font_size > width:
                    chunks.append(chunk)
                    chunk = ""
                chunk += char
            if chunk:
                chunks.append(chunk)
        else:
            chunks = [word]
        for chunk in chunks:
            candidate = (line + " " + chunk).strip()
            if line and sum(map(glyph_units, candidate)) * font_size > width:
                lines.append(line)
                line = chunk
            else:
                line = candidate
    if line:
        lines.append(line)
    if balanced and len(lines) > 1:
        # Avoid one-word orphans in captions without altering word order.
        previous = lines[-2].split()
        last = lines[-1]
        while (
            len(previous) > 1 and sum(map(glyph_units, last)) * font_size < width * 0.36
        ):
            candidate = previous[-1] + " " + last
            if sum(map(glyph_units, candidate)) * font_size > width:
                break
            last = candidate
            previous.pop()
        lines[-2] = " ".join(previous)
        lines[-1] = last
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip() + "…"
        while sum(map(glyph_units, lines[-1])) * font_size > width:
            lines[-1] = lines[-1][:-2] + "…"
    return "\n".join(lines)


def font():
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ):
        if Path(p).is_file():
            return p
    raise ProductionError("trusted_news_font_unavailable")


def draw(filename, size, x, y, extra=""):
    f = font().replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    return (
        f"drawtext=fontfile='{f}':textfile={filename}:expansion=none:fontcolor=0xF2F6F1:fontsize={size}:line_spacing=12:x={x}:y={y}"
        + extra
    )


def card_texts(text, cards):
    """Split narration into readable cards, preferring sentence boundaries.

    Word-count slicing could start a card mid-sentence and leave a lone "."
    card; this keeps whole sentences when they fit the requested card count.
    """
    words = str(text).split()
    if not words:
        return []
    cards = max(1, min(int(cards), len(words)))
    if cards == 1 or len(words) <= 4:
        return [" ".join(words)]
    boundaries = [i + 1 for i, word in enumerate(words) if word[-1:] in ".!?;:"]
    cuts = []
    for n in range(1, cards):
        target = round(len(words) * n / cards)
        window = max(2, len(words) // (cards * 3))
        options = [
            b for b in boundaries if b not in cuts and abs(b - target) <= window
        ]
        cuts.append(min(options, key=lambda b: abs(b - target)) if options else target)
    cuts = sorted({c for c in cuts if 0 < c < len(words)})
    edges = [0, *cuts, len(words)]
    chunks = [" ".join(words[a:b]) for a, b in zip(edges, edges[1:])]
    if len(chunks) != cards:
        chunks = [
            " ".join(words[len(words) * n // cards : len(words) * (n + 1) // cards])
            for n in range(cards)
        ]
    merged = []
    for chunk in chunks:
        if merged and not any(ch.isalnum() for ch in chunk):
            merged[-1] = merged[-1] + " " + chunk
        else:
            merged.append(chunk)
    return merged


def scene(folder, content, section, index, count, length, offset):
    label = {"hook": "ABERTURA", "closing": "CONTEXTO E LIMITES"}.get(
        section["role"],
        {
            "fact": "FATO ATRIBUÍDO",
            "allegation": "ALEGAÇÃO DA FONTE",
            "opinion": "OPINIÃO DA FONTE",
        }.get(section.get("kind"), "ENSAIO ORIGINAL"),
    )
    files = {
        "brand.txt": "SLAX / SOCIAL",
        "status.txt": "PRÉVIA • REVISÃO PENDENTE",
        "label.txt": label,
        "headline.txt": wrap(content["title"], 68, 870, 4),
        "chapter.txt": f"{index + 1:02} / {count:02}   ·   {content['duration']}s",
        "source.txt": "ORIGINAL SINTÉTICO · SEM NOTÍCIA REAL"
        if content.get("synthetic")
        else "FONTES VINCULADAS · PROPOSTA PARA REVISÃO",
        "caption-label.txt": "NARRAÇÃO EM PORTUGUÊS BRASILEIRO",
    }
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf8")
    words = section["text"].split()
    cards = min(max(1, math.ceil(length / 4.5)), max(1, math.ceil(len(words) / 4)))
    texts = card_texts(section["text"], cards)
    filters = [
        "drawbox=x=0:y=0:w=1080:h=1920:color=0x071A19:t=fill",
        "drawbox=x=48:y=92:w=12:h=95:color=0xB5E481:t=fill",
        draw("brand.txt", 43, 80, 95),
        draw("status.txt", 25, 80, 155),
        "drawbox=x=72:y=225:w=936:h=2:color=0x41635A:t=fill",
        draw("label.txt", 29, 72, 280, ":fontcolor=0xB5E481"),
        draw("headline.txt", 68, 72, 350),
        "drawbox=x=72:y=780:w=936:h=420:color=0x15332F:t=fill",
        "drawbox=x=72:y=780:w=7:h=420:color=0xB5E481:t=fill",
        draw("chapter.txt", 25, 108, 812, ":fontcolor=0xB5E481"),
        # Quiet continuous movement; no pseudo charts, counts or popularity scores.
        "drawtext=text='•':expansion=none:fontsize=32:fontcolor=0xB5E481:x='104+12*sin(t*0.8)':y=1150",
        draw("caption-label.txt", 23, 72, 1300, ":fontcolor=0xB0C4B8"),
        "drawbox=x=60:y=1348:w=960:h=192:color=black@0.28:t=fill",
        draw("source.txt", 23, 72, 1600, ":fontcolor=0xB0C4B8"),
        "drawbox=x=72:y=1670:w=936:h=4:color=0x315147:t=fill",
        # Counter is media time, explicitly not engagement.
        f"drawtext=text='|':expansion=none:fontsize=22:fontcolor=0xB5E481:x='72+900*(t+{offset:.6f})/{content['duration']}':y=1655",
    ]
    cards = len(texts)
    for n, text in enumerate(texts):
        filename = f"passage-{n}.txt"
        (folder / filename).write_text(wrap(text, 42, 850, 5), encoding="utf8")
        start = length * n / cards
        end = length * (n + 1) / cards
        filters.append(
            draw(
                filename, 42, 108, 875, f":enable='gte(t,{start:.6f})*lt(t,{end:.6f})'"
            )
        )
    filters.extend(
        ["fade=t=in:d=0.08", f"fade=t=out:st={max(0, length - 0.08):.6f}:d=0.08"]
    )
    return ",".join(filters), {
        "layout": VERSION,
        "section": index,
        "role": section["role"],
        "kind": section.get("kind"),
        "duration": length,
        "cards": cards,
        "max_card_seconds": length / cards,
        "safe_text_box": {"left": 72, "right": 1008, "top": 92, "bottom": 1628},
        "motion": "discrete_text_cards_and_subtle_marker",
        "source_usage": "original_graphics_no_external_media",
    }
