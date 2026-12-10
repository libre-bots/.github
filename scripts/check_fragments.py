#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable
from pathlib import Path

FRAGMENT = re.compile(r"changes/([1-9][0-9]*)\.([a-z]+)\.md")
TYPES = ("breaking", "deprecation", "feature", "optimization", "bugfix", "documentation", "internal")
TYPE_LIST = f"{', '.join(TYPES[:-1])} or {TYPES[-1]}"
GUIDE = "https://github.com/libre-bots/.github/blob/main/CONTRIBUTING.md#changelog-fragments"


def fragment_problems(pull_request: int, added: Iterable[str], root: Path) -> tuple[list[str], list[str]]:
    """The errors and warnings about the changelog fragments a pull request adds; no errors when it adds a valid one
    and nothing else below changes/.

    `added` holds the paths the pull request adds below changes/, relative to `root`. A fragment that names another
    pull request, as a revert brings back, is only a warning.
    """
    errors: list[str] = []
    warnings: list[str] = []
    valid = 0
    for path in added:
        match = FRAGMENT.fullmatch(path)
        if match is None:
            errors.append(f"{path} is not named changes/<pull request number>.<type>.md.")
        elif match[2] not in TYPES:
            errors.append(f"{path} has the unknown type {match[2]}; use {TYPE_LIST}.")
        elif int(match[1]) != pull_request:
            warnings.append(f"{path} names pull request {match[1]}, but this is pull request {pull_request}.")
        elif not (root / path).read_text(encoding="utf-8").strip():
            errors.append(f"{path} is empty; say in one short line what changed, see {GUIDE}.")
        else:
            valid += 1
    if not valid:
        errors.append(
            f"Add a changelog fragment changes/{pull_request}.<type>.md, with the type {TYPE_LIST}, that says in "
            f"one short line what changed; see {GUIDE}."
        )
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the changelog fragments a pull request adds; reads the added paths from standard input."
    )
    parser.add_argument("--pull-request", type=int, required=True)
    args = parser.parse_args()
    added = [line.strip() for line in sys.stdin if line.strip()]
    errors, warnings = fragment_problems(args.pull_request, added, Path.cwd())
    for error in errors:
        print(f"::error::{error}")
    for warning in warnings:
        print(f"::warning::{warning}")
    if not errors:
        print(f"Found {', '.join(added)}.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
