import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from next_version import checked_version, last_stable_tag, next_version

TODAY = date(2026, 11, 25)


@pytest.mark.parametrize(
    ("tags", "head_tags", "bump", "prerelease", "scheme", "expected"),
    [
        ([], [], "minor", False, "semver", "v0.1.0"),
        (["v0.1.0"], [], "patch", False, "semver", "v0.1.1"),
        (["v0.1.0"], [], "major", False, "semver", "v0.2.0"),
        (["v1.2.3"], [], "major", False, "semver", "v2.0.0"),
        (["v1.2.3"], [], "minor", True, "semver", "v1.3.0-rc.1"),
        (["v1.2.3", "v1.3.0-rc.1"], [], "minor", True, "semver", "v1.3.0-rc.2"),
        (["v1.2.3", "v1.3.0-rc.2"], [], "minor", False, "semver", "v1.3.0"),
        (["v1.2.3", "v1.3.0"], ["v1.3.0"], "patch", False, "semver", "v1.3.0"),
        (["v1.2.3", "junk", "release-1"], [], "patch", False, "semver", "v1.2.4"),
        (["v1.2.3", "v1.3.0-rc.1"], ["v1.3.0-rc.1"], "minor", True, "semver", "v1.3.0-rc.1"),
        (["v01.2.3"], ["v01.2.3"], "patch", False, "semver", "v0.0.1"),
        (["v2026.11.0"], ["v2026.11.0"], "patch", False, "calver", "v2026.11.0"),
        (["v2026.011.1"], [], "patch", False, "calver", "v2026.11.0"),
        ([], [], "patch", False, "calver", "v2026.11.0"),
        (["v2026.11.0"], [], "patch", False, "calver", "v2026.11.1"),
        (["v2026.10.3"], [], "patch", False, "calver", "v2026.11.0"),
        (["v2026.10.3"], ["v2026.10.3"], "patch", False, "calver", "v2026.10.3"),
        (["v2026.10.3"], [], "", False, "calver", "v2026.11.0"),
    ],
)
def test_next_version(tags, head_tags, bump, prerelease, scheme, expected):
    result = next_version(tags, head_tags, bump, prerelease, scheme, TODAY)
    assert result.tag == expected


def test_previous_tag_spans_candidates():
    result = next_version(["v1.2.3", "v1.3.0-rc.2"], [], "minor", False, "semver", TODAY)
    assert result.previous_tag == "v1.2.3"


def test_previous_tag_of_candidate_is_newest_tag():
    result = next_version(["v1.2.3", "v1.3.0-rc.1"], [], "minor", True, "semver", TODAY)
    assert result.previous_tag == "v1.3.0-rc.1"


def test_previous_tag_empty_without_tags():
    assert next_version([], [], "minor", False, "semver", TODAY).previous_tag == ""


def test_previous_tag_on_rerun():
    result = next_version(["v1.2.3", "v1.3.0"], ["v1.3.0"], "patch", False, "semver", TODAY)
    assert result.previous_tag == "v1.2.3"


def test_python_version():
    result = next_version(["v1.2.3", "v1.3.0-rc.1"], [], "minor", True, "semver", TODAY)
    assert result.semver == "1.3.0-rc.2"
    assert result.python == "1.3.0rc2"
    assert result.prerelease


def test_calver_rerun_keeps_previous_tag_across_months():
    result = next_version(["v2026.9.0", "v2026.10.3"], ["v2026.10.3"], "", False, "calver", TODAY)
    assert result.tag == "v2026.10.3"
    assert result.previous_tag == "v2026.9.0"


def test_semver_requires_bump():
    with pytest.raises(ValueError):
        next_version([], [], "", False, "semver", TODAY)


def test_unknown_bump_fails():
    with pytest.raises(ValueError):
        next_version([], [], "huge", False, "semver", TODAY)


def test_calver_rejects_prerelease():
    with pytest.raises(ValueError):
        next_version(["v2026.10.3"], [], "", True, "calver", TODAY)


@pytest.mark.parametrize(
    "junk", ["v1.2", "v01.2.3", "v1.2.3-rc.x", "v1.3.0-rc.007", "v1.3.0-rc.0", "v\u0661.2.3"]
)
def test_malformed_tags_are_ignored(junk):
    result = next_version(["v1.2.3", junk], [], "patch", False, "semver", TODAY)
    assert result.tag == "v1.2.4"
    assert result.previous_tag == "v1.2.3"


@pytest.mark.parametrize(
    ("tags", "version", "tag", "previous", "prerelease"),
    [
        ([], "0.1.0", "v0.1.0", "", False),
        (["v1.2.3"], "1.3.0", "v1.3.0", "v1.2.3", False),
        (["v1.2.3", "v1.3.0-rc.1"], "1.3.0-rc.2", "v1.3.0-rc.2", "v1.3.0-rc.1", True),
        (["v1.2.3", "v1.3.0-rc.2"], "1.3.0", "v1.3.0", "v1.2.3", False),
        (["v1.2.3", "v1.3.0"], "1.3.0", "v1.3.0", "v1.2.3", False),
        (["v1.2.3", "junk", "v01.4.0"], "1.2.4", "v1.2.4", "v1.2.3", False),
        (["v2026.11.0"], "2026.12.0", "v2026.12.0", "v2026.11.0", False),
    ],
)
def test_checked_version(tags, version, tag, previous, prerelease):
    result = checked_version(tags, version)
    assert (result.tag, result.previous_tag, result.prerelease) == (tag, previous, prerelease)


def test_checked_version_python_form():
    assert checked_version(["v1.2.3"], "1.3.0-rc.1").python == "1.3.0rc1"


@pytest.mark.parametrize("version", ["v1.3.0", "1.3", "01.3.0", "1.3.0-rc.0", "1.3.0-beta.1", "", "Unreleased"])
def test_checked_version_rejects_malformed(version):
    with pytest.raises(ValueError):
        checked_version(["v1.2.3"], version)


@pytest.mark.parametrize(
    ("tags", "version"),
    [
        (["v1.3.0"], "1.2.4"),
        (["v1.3.0"], "1.3.0-rc.1"),
        (["v1.3.0-rc.2"], "1.3.0-rc.1"),
    ],
)
def test_checked_version_rejects_older_than_a_tag(tags, version):
    with pytest.raises(ValueError):
        checked_version(tags, version)


@pytest.mark.parametrize(("version", "newer_than"), [("0.1.1", "0.2.0"), ("0.2.0", "0.2.0"), ("0.3.0-rc.1", "0.3.0")])
def test_checked_version_rejects_not_newer_than_the_previous_section(version: str, newer_than: str) -> None:
    with pytest.raises(ValueError, match=f"not newer than {newer_than}"):
        checked_version(["v0.1.0"], version, newer_than)


@pytest.mark.parametrize("newer_than", ["", "0.1.0", "0.3.0-rc.2", "Unreleased"])
def test_checked_version_newer_than_the_previous_section(newer_than: str) -> None:
    assert checked_version(["v0.1.0"], "0.3.0", newer_than).tag == "v0.3.0"


@pytest.mark.parametrize(
    ("tags", "bump", "prerelease"),
    [
        (["v1.2.3", "v1.3.0-rc.1"], "patch", False),
        (["v1.3.0", "v1.4.0-rc.1"], "patch", True),
    ],
)
def test_next_version_refuses_what_checked_version_would_refuse(tags, bump, prerelease):
    with pytest.raises(ValueError, match="older than the release"):
        next_version(tags, [], bump, prerelease, "semver", TODAY)


def test_next_version_is_accepted_by_checked_version():
    tags = ["v1.2.3", "v1.3.0-rc.1"]
    proposed = next_version(tags, [], "minor", False, "semver", TODAY)
    assert checked_version(tags, proposed.semver) == proposed


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ([], ""),
        (["v1.3.0-rc.1", "junk"], ""),
        (["v1.2.3", "v1.10.0", "v1.9.9", "v2.0.0-rc.1", "v01.20.0", "vfoo"], "v1.10.0"),
    ],
)
def test_last_stable_tag(tags, expected):
    assert last_stable_tag(tags) == expected


def _git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
         "-c", "tag.gpgsign=false", *args],
        cwd=repo, check=True, capture_output=True, timeout=60,
    )


def test_cli_writes_outputs(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    _git(repo, "tag", "v0.1.0")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "two")
    out = tmp_path / "out.txt"
    env = {**os.environ, "GITHUB_OUTPUT": str(out)}
    script = Path(__file__).parent / "next_version.py"
    lines = [
        "tag=v0.1.1",
        "version=0.1.1",
        "python-version=0.1.1",
        "previous-tag=v0.1.0",
        "prerelease=false",
    ]
    for runs in (1, 2):
        subprocess.run(
            [sys.executable, str(script), "--bump", "patch"],
            cwd=repo, env=env, check=True, capture_output=True, timeout=60,
        )
        assert out.read_text().splitlines() == lines * runs


def test_cli_calver_without_bump(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    script = Path(__file__).parent / "next_version.py"
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
    result = subprocess.run(
        [sys.executable, str(script), "--scheme", "calver"],
        cwd=repo, env=env, check=True, capture_output=True, text=True, timeout=60,
    )
    assert "prerelease=false" in result.stdout.splitlines()


def test_cli_checks_a_given_version(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    _git(repo, "tag", "v0.1.0")
    script = Path(__file__).parent / "next_version.py"
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
    result = subprocess.run(
        [sys.executable, str(script), "--version", "0.2.0-rc.1"],
        cwd=repo, env=env, check=True, capture_output=True, text=True, timeout=60,
    )
    assert result.stdout.splitlines() == [
        "tag=v0.2.0-rc.1",
        "version=0.2.0-rc.1",
        "python-version=0.2.0rc1",
        "previous-tag=v0.1.0",
        "prerelease=true",
    ]
    failed = subprocess.run(
        [sys.executable, str(script), "--version", "0.0.9"],
        cwd=repo, env=env, capture_output=True, text=True, timeout=60,
    )
    assert failed.returncode == 1
    assert "older than the release v0.1.0" in failed.stderr
    below = subprocess.run(
        [sys.executable, str(script), "--version", "0.2.0", "--newer-than", "0.3.0"],
        cwd=repo, env=env, capture_output=True, text=True, timeout=60,
    )
    assert below.returncode == 1
    assert "0.2.0 is not newer than 0.3.0" in below.stderr


def test_cli_refuses_an_empty_version(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    script = Path(__file__).parent / "next_version.py"
    failed = subprocess.run(
        [sys.executable, str(script), "--version", ""], cwd=repo, capture_output=True, text=True, timeout=60,
    )
    assert failed.returncode == 1
    assert "not a release version" in failed.stderr


def test_cli_last_stable_is_reachable_from_head(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    _git(repo, "tag", "v0.1.0")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "two")
    _git(repo, "tag", "v0.2.0-rc.1")
    _git(repo, "checkout", "-q", "-b", "side", "HEAD~1")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "side")
    _git(repo, "tag", "v0.3.0")
    _git(repo, "checkout", "-q", "main")
    script = Path(__file__).parent / "next_version.py"
    result = subprocess.run(
        [sys.executable, str(script), "--last-stable"],
        cwd=repo, check=True, capture_output=True, text=True, timeout=60,
    )
    assert result.stdout == "v0.1.0\n"


def test_cli_last_stable_from_a_given_commit(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "one")
    _git(repo, "tag", "v0.1.0")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "two")
    _git(repo, "tag", "v0.2.0")
    script = Path(__file__).parent / "next_version.py"
    for args, expected in ((["--last-stable"], "v0.2.0\n"), (["--last-stable", "HEAD^"], "v0.1.0\n")):
        result = subprocess.run(
            [sys.executable, str(script), *args], cwd=repo, check=True, capture_output=True, text=True, timeout=60,
        )
        assert result.stdout == expected
