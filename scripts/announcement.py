#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys

TEXT_LIMIT = 4000
COMPONENTS_V2 = 1 << 15
CONTAINER, TEXT_DISPLAY, ACTION_ROW, BUTTON, LINK = 17, 10, 1, 2, 5
COLOUR = re.compile(r"#[0-9A-Fa-f]{6}")


def _discord_length(text: str) -> int:
    # UTF-16 code units never undercount, whether Discord counts those or code points.
    return len(text.encode("utf-16-le")) // 2


def description(notes: str, url: str, limit: int) -> str:
    """The notes in at most `limit` characters, cut after the last whole line that fits and linked to the full notes.

    Raises ValueError when `limit` cannot hold that link.
    """
    notes = notes.strip()
    if _discord_length(notes) <= limit:
        return notes
    more = f"\n\n[Full release notes]({url})"
    if _discord_length(more.strip()) > limit:
        raise ValueError(f"{limit} characters cannot hold the link to the full release notes")
    used = _discord_length(more)
    kept: list[str] = []
    for line in notes.splitlines():
        used += _discord_length(line) + (1 if kept else 0)
        if used > limit:
            break
        kept.append(line)
    return ("\n".join(kept).rstrip() + more).strip()


def discord_message(name: str, version: str, url: str, colour: str, notes: str) -> dict[str, object]:
    """The webhook message announcing a release in Components V2: a container in the bot's colour with the title, the
    notes and a button to the release, and no mentions."""
    if not COLOUR.fullmatch(colour):
        raise ValueError(f"colour must look like #EF9F27, not {colour!r}")
    title = f"## {name} {version}"
    parts: list[dict[str, object]] = [{"type": TEXT_DISPLAY, "content": title}]
    text = description(notes, url, TEXT_LIMIT - _discord_length(title))
    if text:
        parts.append({"type": TEXT_DISPLAY, "content": text})
    button = {"type": BUTTON, "style": LINK, "label": "Release notes", "url": url}
    parts.append({"type": ACTION_ROW, "components": [button]})
    return {
        "flags": COMPONENTS_V2,
        "components": [{"type": CONTAINER, "accent_color": int(colour[1:], 16), "components": parts}],
        "allowed_mentions": {"parse": []},
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Write the Discord webhook message for a release; reads the release notes from standard input."
    )
    parser.add_argument("--name", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--url", required=True)
    parser.add_argument("--colour", required=True)
    args = parser.parse_args()
    try:
        message = discord_message(args.name, args.version, args.url, args.colour, sys.stdin.read())
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    json.dump(message, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
