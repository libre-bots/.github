from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from check_fragments import TYPES, fragment_problems

SCRIPT = Path(__file__).parent / "check_fragments.py"


def _write(root: Path, path: str, text: str = "Add tiers that change a post's emoji\n") -> str:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "kind", ["breaking", "deprecation", "feature", "optimization", "bugfix", "documentation", "internal"]
)
def test_accepts_a_fragment_of_every_type(tmp_path: Path, kind: str) -> None:
    assert fragment_problems(12, [_write(tmp_path, f"changes/12.{kind}.md")], tmp_path) == ([], [])


def test_accepts_two_types_for_one_pull_request(tmp_path: Path) -> None:
    added = [_write(tmp_path, "changes/12.feature.md"), _write(tmp_path, "changes/12.breaking.md")]
    assert fragment_problems(12, added, tmp_path) == ([], [])


def test_missing_fragment_fails(tmp_path: Path) -> None:
    errors, _ = fragment_problems(12, [], tmp_path)
    assert len(errors) == 1
    assert "changes/12.<type>.md" in errors[0]
    assert errors[0].endswith("see https://github.com/libre-bots/.github/blob/main/CONTRIBUTING.md#changelog-fragments.")


def test_types_are_those_towncrier_lists_and_internal() -> None:
    config = tomllib.loads((SCRIPT.parent.parent / "towncrier.toml").read_text(encoding="utf-8"))
    listed = tuple(kind["directory"] for kind in config["tool"]["towncrier"]["type"])
    assert TYPES == (*listed, "internal")


@pytest.mark.parametrize(
    ("path", "reason"),
    [
        ("changes/12.feature.txt", "is not named"),
        ("changes/12.feature", "is not named"),
        ("changes/012.bugfix.md", "is not named"),
        ("changes/12.feature.1.md", "is not named"),
        ("changes/+tidy.bugfix.md", "is not named"),
        ("changes/sub/12.bugfix.md", "is not named"),
        ("changes/12.misc.md", "unknown type misc"),
        ("changes/12.fix.md", "unknown type fix"),
        ("changes/12.Feature.md", "is not named"),
    ],
)
def test_invalid_fragment_fails(tmp_path: Path, path: str, reason: str) -> None:
    errors, _ = fragment_problems(12, [_write(tmp_path, path)], tmp_path)
    assert reason in errors[0]
    assert "Add a changelog fragment" in errors[-1]


def test_empty_fragment_fails(tmp_path: Path) -> None:
    errors, _ = fragment_problems(12, [_write(tmp_path, "changes/12.bugfix.md", " \n")], tmp_path)
    assert "is empty" in errors[0]


def test_invalid_fragment_next_to_a_valid_one_fails(tmp_path: Path) -> None:
    added = [_write(tmp_path, "changes/12.bugfix.md"), _write(tmp_path, "changes/12.misc.md")]
    assert fragment_problems(12, added, tmp_path) == (
        [
            "changes/12.misc.md has the unknown type misc; use breaking, deprecation, feature, optimization, bugfix, "
            "documentation or internal."
        ],
        [],
    )


def test_fragment_of_another_pull_request_next_to_a_valid_one_warns(tmp_path: Path) -> None:
    added = [_write(tmp_path, "changes/12.bugfix.md"), _write(tmp_path, "changes/11.bugfix.md")]
    assert fragment_problems(12, added, tmp_path) == (
        [],
        ["changes/11.bugfix.md names pull request 11, but this is pull request 12."],
    )


def test_fragment_of_another_pull_request_alone_fails(tmp_path: Path) -> None:
    errors, warnings = fragment_problems(12, [_write(tmp_path, "changes/13.bugfix.md")], tmp_path)
    assert len(errors) == 1
    assert "Add a changelog fragment changes/12.<type>.md" in errors[0]
    assert warnings == ["changes/13.bugfix.md names pull request 13, but this is pull request 12."]


def test_cli_reads_the_added_paths_from_standard_input(tmp_path: Path) -> None:
    _write(tmp_path, "changes/12.bugfix.md")
    passed = subprocess.run(
        [sys.executable, str(SCRIPT), "--pull-request", "12"],
        input="changes/12.bugfix.md\n", cwd=tmp_path, capture_output=True, text=True, timeout=60,
    )
    assert passed.returncode == 0
    _write(tmp_path, "changes/11.bugfix.md")
    warned = subprocess.run(
        [sys.executable, str(SCRIPT), "--pull-request", "12"],
        input="changes/12.bugfix.md\nchanges/11.bugfix.md\n", cwd=tmp_path, capture_output=True, text=True, timeout=60,
    )
    assert warned.returncode == 0
    assert warned.stdout.startswith("::warning::changes/11.bugfix.md names pull request 11")
    failed = subprocess.run(
        [sys.executable, str(SCRIPT), "--pull-request", "12"],
        input="", cwd=tmp_path, capture_output=True, text=True, timeout=60,
    )
    assert failed.returncode == 1
    assert failed.stdout.startswith("::error::Add a changelog fragment")
