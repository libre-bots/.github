from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from announcement import TEXT_LIMIT, description, discord_message

SCRIPT = Path(__file__).parent / "announcement.py"
URL = "https://github.com/libre-bots/starboard/releases/tag/v1.3.0"
NOTES = "### New\n\n- Tiers change a post's emoji. ([#13](https://github.com/libre-bots/starboard/pull/13))"


def test_message_is_one_container_without_mentions() -> None:
    assert discord_message("Starboard", "1.3.0", URL, "#EF9F27", NOTES + "\n") == {
        "flags": 1 << 15,
        "components": [
            {
                "type": 17,
                "accent_color": 0xEF9F27,
                "components": [
                    {"type": 10, "content": "## Starboard 1.3.0"},
                    {"type": 10, "content": NOTES},
                    {"type": 1, "components": [{"type": 2, "style": 5, "label": "Release notes", "url": URL}]},
                ],
            }
        ],
        "allowed_mentions": {"parse": []},
    }


def test_message_without_notes_has_no_empty_text() -> None:
    message = json.loads(json.dumps(discord_message("Starboard", "1.3.0", URL, "#EF9F27", "  \n")))
    assert [part["type"] for part in message["components"][0]["components"]] == [10, 1]


def test_title_and_notes_stay_within_the_text_limit() -> None:
    notes = "\n".join("x" * 90 for _ in range(100))
    message = json.loads(json.dumps(discord_message("Starboard", "1.3.0", URL, "#EF9F27", notes)))
    texts = [part["content"] for part in message["components"][0]["components"] if part["type"] == 10]
    assert sum(len(text) for text in texts) <= TEXT_LIMIT


@pytest.mark.parametrize("colour", ["EF9F27", "#EF9F2", "#EF9F27FF", "#GG9F27", "", "#ef9f27\n"])
def test_message_rejects_a_malformed_colour(colour: str) -> None:
    with pytest.raises(ValueError):
        discord_message("Starboard", "1.3.0", URL, colour, NOTES)


def test_description_at_the_limit_is_kept() -> None:
    notes = "x" * TEXT_LIMIT
    assert description(notes, URL, TEXT_LIMIT) == notes


def test_long_description_is_cut_at_a_line_and_links_the_notes() -> None:
    lines = [f"- Entry {n} " + "x" * 80 for n in range(100)]
    result = description("\n".join(lines), URL, TEXT_LIMIT)
    assert len(result) <= TEXT_LIMIT
    kept, link = result.split("\n\n")
    assert link == f"[Full release notes]({URL})"
    assert kept.splitlines() == lines[: len(kept.splitlines())]
    assert len(kept) + len(lines[len(kept.splitlines())]) + 1 + len("\n\n" + link) > TEXT_LIMIT


def test_cut_keeps_a_last_line_that_fits_exactly() -> None:
    notes = "aaaaaaaaaa\nb\n" + "c" * 500
    fitting = f"aaaaaaaaaa\nb\n\n[Full release notes]({URL})"
    assert description(notes, URL, len(fitting)) == fitting
    assert description(notes, URL, len(fitting) - 1) == f"aaaaaaaaaa\n\n[Full release notes]({URL})"


def test_description_counts_emoji_as_two() -> None:
    notes = "\U0001f31f" * 2000 + "\nmore"
    result = description(notes, URL, TEXT_LIMIT)
    assert result == f"[Full release notes]({URL})"


def test_description_refuses_a_limit_without_room_for_the_link() -> None:
    with pytest.raises(ValueError):
        description("x" * 100, URL, len(f"[Full release notes]({URL})") - 1)


def test_description_with_room_only_for_the_link() -> None:
    link = f"[Full release notes]({URL})"
    assert description("x" * 100, URL, len(link)) == link


def test_cli_writes_the_message(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--name", "Starboard", "--version", "1.3.0", "--url", URL, "--colour", "#EF9F27"],
        input=NOTES, capture_output=True, text=True, check=True, timeout=60,
    )
    assert json.loads(result.stdout) == discord_message("Starboard", "1.3.0", URL, "#EF9F27", NOTES)
    failed = subprocess.run(
        [sys.executable, str(SCRIPT), "--name", "S", "--version", "1", "--url", URL, "--colour", "orange"],
        input=NOTES, capture_output=True, text=True, timeout=60,
    )
    assert failed.returncode == 1
