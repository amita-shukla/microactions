"""Refresh standalone eye, bodyweight, and hydration cards from their catalogs."""

import argparse
import json
from html import escape
from pathlib import Path


HERE = Path(__file__).resolve().parent
LABELS = {"bodyweight": "Bodyweight exercises", "eyes": "Eye exercises", "hydration": "Hydration"}
START = "<!-- cards:start -->"
END = "<!-- cards:end -->"


def card_markup(card):
    """Render a card while preserving the original layout, IDs, and timer hooks."""
    category = card["category"]
    hydration = category == "hydration"
    indent = "    " if hydration else "      "
    slug = escape(card["id"])
    heading_id = "card-title" if hydration else f'{slug.split("-", 1)[-1]}-title'
    heading = "h1" if hydration else "h2"
    article_id = "" if hydration else f' id="{slug}"'
    img_class = ' class="illustration"' if hydration else ""
    media = card["media"]
    lines = [
        f'<article{article_id} aria-labelledby="{heading_id}">',
        f'  <p class="category">{LABELS[category]}</p>',
        f'  <{heading} id="{heading_id}">{escape(card["title"], quote=False)}</{heading}>',
        f'  <p class="duration">About {card["estimatedSeconds"]} seconds</p>',
        f'  <img{img_class} src="{escape(media["svg"])}" width="{media["width"]}" '
        f'height="{media["height"]}" alt="" />',
        '  <ol>',
        *(f'    <li>{escape(text, quote=False)}</li>' for text in card["instructions"]),
        '  </ol>',
    ]
    if "timer" in card:
        timer = card["timer"]
        seconds = timer["seconds"]
        lines += [
            f'  <button type="button" data-seconds="{seconds}" aria-describedby="timer-hint">'
            f'Start {seconds}-second timer</button>',
            '  <span class="countdown" aria-hidden="true"></span>',
            f'  <p class="timer-hint" id="timer-hint">{escape(timer["hint"], quote=False)}</p>',
            '  <p class="status" role="status"></p>',
        ]
    lines.append('</article>')
    return "\n".join(indent + line for line in lines)


def refresh_preview(preview, cards):
    # Keep styles and scripts in the existing HTML; only replace the card markup.
    before, start, rest = preview.partition(START)
    _, end, after = rest.partition(END)
    if not start or not end:
        raise ValueError("Expected cards:start and cards:end markers")
    indent = before.rsplit("\n", 1)[-1]
    return f"{before}{start}\n" + "\n".join(map(card_markup, cards)) + f"\n{indent}{end}{after}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the previews are up to date.")
    args = parser.parse_args()
    updates = []
    for category in LABELS:
        folder = HERE / category
        cards = json.loads((folder / "cards.json").read_text(encoding="utf-8"))
        path = folder / "preview.html"
        preview = path.read_text(encoding="utf-8")
        generated = refresh_preview(preview, cards)
        if preview != generated:
            updates.append((path, generated))
    if args.check and updates:
        parser.exit(1, "Outdated previews: " + ", ".join(str(path.relative_to(HERE)) for path, _ in updates) + "\n")
    for path, generated in updates:
        path.write_text(generated, encoding="utf-8")


if __name__ == "__main__":
    main()
