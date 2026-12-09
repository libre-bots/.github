#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys

DESCRIPTION_LIMIT = 4096
COLOUR = re.compile(r"#[0-9A-Fa-f]{6}")


def _discord_length(text: str) -> int:
    # UTF-16 code units never undercount, whether Discord counts those or code points.
    return len(text.encode("utf-16-le")) // 2


def description(notes: str, url: str) -> str:
    """The notes as an embed description, cut after the last whole line that fits and linked to the full notes."""
    notes = notes.strip()
    if _discord_length(notes) <= DESCRIPTION_LIMIT:
        return notes
    more = f"\n\n[Full release notes]({url})"
    used = _discord_length(more)
    kept: list[str] = []
    for line in notes.splitlines():
        used += _discord_length(line) + 1
        if used > DESCRIPTION_LIMIT:
            break
        kept.append(line)
    return ("\n".join(kept).rstrip() + more).strip()


def discord_message(name: str, version: str, url: str, colour: str, notes: str) -> dict[str, object]:
    """The webhook message announcing a release: one embed that links to the release, and no mentions."""
    if not COLOUR.fullmatch(colour):
        raise ValueError(f"colour must look like #EF9F27, not {colour!r}")
    embed = {
        "title": f"{name} {version}",
        "url": url,
        "color": int(colour[1:], 16),
        "description": description(notes, url),
    }
    return {"embeds": [embed], "allowed_mentions": {"parse": []}}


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
