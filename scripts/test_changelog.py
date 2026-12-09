from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from changelog import completed, dependency_line, dependency_updates, section, top_version, towncrier_config

SCRIPT = Path(__file__).parent / "changelog.py"

HEAD = "# Changelog\n\n<!-- towncrier release notes start -->\n\n"
RELEASE = (
    "## 1.3.0 (2026-12-09)\n\n"
    "### Breaking Changes\n\n"
    "- Rename the key `stars` to `threshold` ([#14](https://github.com/libre-bots/starboard/pull/14))\n\n"
    "### Features\n\n"
    "- Add tiers that change a post's emoji ([#13](https://github.com/libre-bots/starboard/pull/13))\n\n"
    "---\n"
)
CANDIDATE = (
    "## 1.3.0-rc.1 (2026-12-01)\n\n### Features\n\n- Add tiers ([#13](https://github.com/libre-bots/starboard/pull/13))"
    "\n\nNo dependency updates.\n\n---\n"
)
OLDER = (
    "## 1.2.3 (2026-11-20)\n\n### Bugfixes\n\n- Keep a post's colour ([#9](https://github.com/libre-bots/starboard/pull/9))"
    "\n\n1 dependency update.\n\n---\n"
)
CONFIG = """[tool.towncrier]
directory = "changes"
type = [
    { name = "Features", directory = "feature", showcontent = true },
]
"""


def test_top_version_is_the_first_section() -> None:
    assert top_version(HEAD + RELEASE + OLDER) == "1.3.0"


@pytest.mark.parametrize("text", ["", HEAD, "# Changelog\n\n## Unreleased\n", "## 1.3.0\n"])
def test_top_version_without_a_section(text: str) -> None:
    assert top_version(text) is None


def test_section_is_the_text_between_the_heading_and_the_separator() -> None:
    assert section(HEAD + RELEASE + OLDER, "1.2.3") == (
        "### Bugfixes\n\n- Keep a post's colour ([#9](https://github.com/libre-bots/starboard/pull/9))\n\n"
        "1 dependency update."
    )
    assert section(HEAD + RELEASE + OLDER, "1.3.0") == RELEASE.split("\n\n", 1)[1].removesuffix("---\n").strip()


def test_section_keeps_a_rule_before_its_end() -> None:
    text = HEAD + "## 1.3.0 (2026-12-09)\n\n- Add tiers\n\n---\n\n- Add forwards\n\n---\n" + OLDER
    assert section(text, "1.3.0") == "- Add tiers\n\n---\n\n- Add forwards"


def test_section_ends_at_any_section_heading() -> None:
    text = HEAD + "## 1.3.0 (2026-12-09)\n\n- New.\n\n## Notes\n\nNot part of 1.3.0.\n\n" + OLDER
    assert section(text, "1.3.0") == "- New."
    assert top_version("## Unreleased\n\n- Soon.\n\n" + RELEASE) == "1.3.0"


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


def test_completed_adds_the_dependency_line_before_the_separator() -> None:
    text = completed(HEAD + RELEASE + OLDER, "1.3.0", 2)
    assert section(text, "1.3.0").endswith("pull/13))\n\n2 dependency updates.")
    assert text == HEAD + RELEASE.removesuffix("---\n") + "2 dependency updates.\n\n---\n" + OLDER


def test_completed_on_the_only_section_ends_with_the_separator() -> None:
    text = completed(HEAD + "## 0.1.0 (2026-12-09)\n\nNo significant changes.\n\n---", "0.1.0", 0)
    assert text == HEAD + "## 0.1.0 (2026-12-09)\n\nNo significant changes.\n\nNo dependency updates.\n\n---\n"


def test_completed_without_the_separator_fails() -> None:
    with pytest.raises(ValueError, match="does not end with ---"):
        completed(HEAD + "## 1.3.0 (2026-12-09)\n\n- Add tiers\n\n## Notes\n\nKept.\n", "1.3.0", 0)


def test_completed_final_release_drops_its_candidates() -> None:
    other = CANDIDATE.replace("1.3.0-rc.1", "1.2.0-rc.1")
    text = completed(HEAD + RELEASE + CANDIDATE.replace("rc.1", "rc.2") + CANDIDATE + OLDER + other, "1.3.0", 0)
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        "## 1.3.0 (2026-12-09)",
        "## 1.2.3 (2026-11-20)",
        "## 1.2.0-rc.1 (2026-12-01)",
    ]
    assert text.count("\n---\n") == 3
    assert "---\n## 1.2.3" in text


def test_completed_dropping_the_last_section_leaves_one_newline() -> None:
    text = completed(HEAD + RELEASE + CANDIDATE, "1.3.0", 0)
    assert text.endswith("pull/13))\n\nNo dependency updates.\n\n---\n")


def test_completed_candidate_keeps_earlier_candidates() -> None:
    first = CANDIDATE.replace("No dependency updates.\n\n", "")
    text = completed(HEAD + first.replace("rc.1", "rc.2") + CANDIDATE + OLDER, "1.3.0-rc.2", 1)
    assert top_version(text) == "1.3.0-rc.2"
    assert section(text, "1.3.0-rc.2").endswith("pull/13))\n\n1 dependency update.")
    assert section(text, "1.3.0-rc.1") == section(CANDIDATE, "1.3.0-rc.1")


def test_completed_without_the_section_fails() -> None:
    with pytest.raises(ValueError):
        completed(HEAD + OLDER, "1.3.0", 0)


@pytest.mark.parametrize("header", ["[tool.towncrier]", "[tool.towncrier]  # shared settings"])
def test_towncrier_config_names_the_template(header: str) -> None:
    config = CONFIG.replace("[tool.towncrier]", header)
    text = towncrier_config(config, ".shared/scripts/changelog-template.md")
    expected = tomllib.loads(config)["tool"]["towncrier"] | {"template": ".shared/scripts/changelog-template.md"}
    assert tomllib.loads(text)["tool"]["towncrier"] == expected


def test_towncrier_config_refuses_a_template_of_its_own() -> None:
    config = CONFIG.replace('directory = "changes"', 'directory = "changes"\ntemplate = "changes/template.md"')
    with pytest.raises(ValueError, match="names a template"):
        towncrier_config(config, ".shared/scripts/changelog-template.md")


@pytest.mark.parametrize("config", ['[tool.black]\nline-length = 120\n', 'tool.towncrier.directory = "changes"\n'])
def test_towncrier_config_without_the_table_fails(config: str) -> None:
    with pytest.raises(ValueError, match="no \\[tool.towncrier\\] table"):
        towncrier_config(config, ".shared/scripts/changelog-template.md")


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


def test_cli_writes_the_towncrier_config(tmp_path: Path) -> None:
    config = tmp_path / "towncrier.toml"
    config.write_text(CONFIG, encoding="utf-8")
    written = subprocess.run(
        [sys.executable, str(SCRIPT), "towncrier-config", "--template", "shared/template.md", str(config)],
        capture_output=True, text=True, check=True, timeout=60,
    )
    assert written.stdout == CONFIG.replace("[tool.towncrier]\n", '[tool.towncrier]\ntemplate = "shared/template.md"\n')


def test_cli_fails_on_a_missing_section(tmp_path: Path) -> None:
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text(HEAD, encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "section", "--version", "1.3.0", str(changelog)],
        capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 1
    assert "no section for 1.3.0" in result.stderr
