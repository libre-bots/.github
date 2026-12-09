from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from announcement import DESCRIPTION_LIMIT, description, discord_message

SCRIPT = Path(__file__).parent / "announcement.py"
URL = "https://github.com/libre-bots/starboard/releases/tag/v1.3.0"
NOTES = "### New\n\n- Tiers change a post's emoji. ([#13](https://github.com/libre-bots/starboard/pull/13))"


def test_message_is_one_embed_without_mentions() -> None:
    assert discord_message("Starboard", "1.3.0", URL, "#EF9F27", NOTES + "\n") == {
        "embeds": [{"title": "Starboard 1.3.0", "url": URL, "color": 0xEF9F27, "description": NOTES}],
        "allowed_mentions": {"parse": []},
    }


@pytest.mark.parametrize("colour", ["EF9F27", "#EF9F2", "#EF9F27FF", "#GG9F27", "", "#ef9f27\n"])
def test_message_rejects_a_malformed_colour(colour: str) -> None:
    with pytest.raises(ValueError):
        discord_message("Starboard", "1.3.0", URL, colour, NOTES)


def test_description_at_the_limit_is_kept() -> None:
    notes = "x" * DESCRIPTION_LIMIT
    assert description(notes, URL) == notes


def test_long_description_is_cut_at_a_line_and_links_the_notes() -> None:
    lines = [f"- Entry {n} " + "x" * 80 for n in range(100)]
    result = description("\n".join(lines), URL)
    assert len(result) <= DESCRIPTION_LIMIT
    kept, link = result.split("\n\n")
    assert link == f"[Full release notes]({URL})"
    assert kept.splitlines() == lines[: len(kept.splitlines())]
    assert len(kept) + len(lines[len(kept.splitlines())]) + 1 + len("\n\n" + link) > DESCRIPTION_LIMIT


def test_description_counts_emoji_as_two() -> None:
    notes = "\U0001f31f" * 2048 + "\nmore"
    result = description(notes, URL)
    assert result == f"[Full release notes]({URL})"


def test_cli_writes_the_message(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--name", "Starboard", "--version", "1.3.0", "--url", URL, "--colour", "#EF9F27"],
        input=NOTES, capture_output=True, text=True, check=True,
    )
    assert json.loads(result.stdout)["embeds"][0]["color"] == 0xEF9F27
    failed = subprocess.run(
        [sys.executable, str(SCRIPT), "--name", "S", "--version", "1", "--url", URL, "--colour", "orange"],
        input=NOTES, capture_output=True, text=True,
    )
    assert failed.returncode == 1
