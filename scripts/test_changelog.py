from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from changelog import completed, dependency_line, dependency_updates, section, top_version

SCRIPT = Path(__file__).parent / "changelog.py"

HEAD = "# Changelog\n\n<!-- towncrier release notes start -->\n\n"
RELEASE = (
    "## 1.3.0 (2026-12-09)\n\n"
    "### Breaking changes\n\n"
    "- The key `stars` is now `threshold`. ([#14](https://github.com/libre-bots/starboard/pull/14))\n\n"
    "### New\n\n"
    "- Tiers change a post's emoji. ([#13](https://github.com/libre-bots/starboard/pull/13))\n\n\n"
)
CANDIDATE = "## 1.3.0-rc.1 (2026-12-01)\n\n### New\n\n- Tiers. ([#13](https://github.com/libre-bots/starboard/pull/13))\n\n\n"
OLDER = "## 1.2.3 (2026-11-20)\n\n### Fixed\n\n- Posts keep their colour. ([#9](https://github.com/libre-bots/starboard/pull/9))\n"


def test_top_version_is_the_first_section() -> None:
    assert top_version(HEAD + RELEASE + OLDER) == "1.3.0"


@pytest.mark.parametrize("text", ["", HEAD, "# Changelog\n\n## Unreleased\n", "## 1.3.0\n"])
def test_top_version_without_a_section(text: str) -> None:
    assert top_version(text) is None


def test_section_is_the_text_below_the_heading() -> None:
    assert section(HEAD + RELEASE + OLDER, "1.2.3") == (
        "### Fixed\n\n- Posts keep their colour. ([#9](https://github.com/libre-bots/starboard/pull/9))"
    )
    assert section(HEAD + RELEASE + OLDER, "1.3.0") == RELEASE.split("\n\n", 1)[1].strip()


def test_section_ends_at_any_section_heading() -> None:
    text = HEAD + "## 1.3.0 (2026-12-09)\n\n- New.\n\n## Notes\n\nNot part of 1.3.0.\n\n" + OLDER
    assert section(text, "1.3.0") == "- New."
    assert top_version("## Unreleased\n\n- Soon.\n\n" + RELEASE) == "1.3.0"


def test_completed_adds_the_line_before_a_following_heading() -> None:
    text = completed(HEAD + "## 1.3.0 (2026-12-09)\n\n- New.\n\n## Notes\n\nKept.\n", "1.3.0", 0)
    assert text == HEAD + "## 1.3.0 (2026-12-09)\n\n- New.\n\nNo dependency updates.\n\n## Notes\n\nKept.\n"


def test_section_of_a_missing_version_fails() -> None:
    with pytest.raises(ValueError):
        section(HEAD + OLDER, "1.3.0")


@pytest.mark.parametrize(
    ("count", "line"), [(0, "No dependency updates."), (1, "1 dependency update."), (7, "7 dependency updates.")]
)
def test_dependency_line(count: int, line: str) -> None:
    assert dependency_line(count) == line


@pytest.mark.parametrize("count", [0, 1, 7])
def test_dependency_updates_reads_the_closing_line(count: int) -> None:
    assert dependency_updates(completed(HEAD + RELEASE + OLDER, "1.3.0", count), "1.3.0") == count


def test_dependency_updates_without_the_line_fails() -> None:
    with pytest.raises(ValueError, match="does not end with a dependency line"):
        dependency_updates(HEAD + RELEASE + OLDER, "1.3.0")


def test_completed_adds_the_dependency_line_to_the_end_of_the_section() -> None:
    text = completed(HEAD + RELEASE + OLDER, "1.3.0", 2)
    assert section(text, "1.3.0").endswith("pull/13))\n\n2 dependency updates.")
    assert text.endswith("pull/13))\n\n2 dependency updates.\n\n\n" + OLDER)


def test_completed_on_the_only_section_ends_with_a_newline() -> None:
    text = completed(HEAD + "## 0.1.0 (2026-12-09)\n\nNo significant changes.", "0.1.0", 0)
    assert text == HEAD + "## 0.1.0 (2026-12-09)\n\nNo significant changes.\n\nNo dependency updates.\n"


def test_completed_final_release_drops_its_candidates() -> None:
    other = CANDIDATE.replace("1.3.0-rc.1", "1.2.0-rc.1")
    text = completed(HEAD + RELEASE + CANDIDATE.replace("rc.1", "rc.2") + CANDIDATE + OLDER + other, "1.3.0", 0)
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## 1.3.0 (2026-12-09)",
        "## 1.2.3 (2026-11-20)",
        "## 1.2.0-rc.1 (2026-12-01)",
    ]


def test_completed_dropping_the_last_section_leaves_one_newline() -> None:
    text = completed(HEAD + RELEASE + CANDIDATE, "1.3.0", 0)
    assert text.endswith("pull/13))\n\nNo dependency updates.\n")


def test_completed_candidate_keeps_earlier_candidates() -> None:
    text = completed(HEAD + CANDIDATE.replace("rc.1", "rc.2") + CANDIDATE + OLDER, "1.3.0-rc.2", 1)
    assert top_version(text) == "1.3.0-rc.2"
    assert section(text, "1.3.0-rc.2").endswith("pull/13))\n\n1 dependency update.")
    assert section(text, "1.3.0-rc.1") == section(CANDIDATE, "1.3.0-rc.1")


def test_completed_without_the_section_fails() -> None:
    with pytest.raises(ValueError):
        completed(HEAD + OLDER, "1.3.0", 0)


def test_cli_reads_standard_input_and_completes_in_place(tmp_path: Path) -> None:
    top = subprocess.run(
        [sys.executable, str(SCRIPT), "top-version", "-"],
        input=HEAD + RELEASE, capture_output=True, text=True, check=True, timeout=60,
    )
    assert top.stdout == "1.3.0\n"
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(HEAD + RELEASE + OLDER, encoding="utf-8")
    subprocess.run(
        [sys.executable, str(SCRIPT), "complete", "--version", "1.3.0", "--dependency-updates", "1", str(changelog)],
        check=True, timeout=60,
    )
    shown = subprocess.run(
        [sys.executable, str(SCRIPT), "section", "--version", "1.3.0", str(changelog)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    assert shown.stdout.endswith("pull/13))\n\n1 dependency update.\n")
    counted = subprocess.run(
        [sys.executable, str(SCRIPT), "dependency-updates", "--version", "1.3.0", str(changelog)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    assert counted.stdout == "1\n"


def test_cli_fails_on_a_missing_section(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(HEAD, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "section", "--version", "1.3.0", str(changelog)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 1
    assert "no section for 1.3.0" in result.stderr
