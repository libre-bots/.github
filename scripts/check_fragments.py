#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable
from pathlib import Path

FRAGMENT = re.compile(r"changes/([1-9][0-9]*)\.([a-z]+)\.md")
TYPES = ("feature", "fix", "breaking", "internal")


def fragment_errors(pull_request: int, added: Iterable[str], root: Path) -> list[str]:
    """What is wrong with the changelog fragments a pull request adds, empty when it adds a valid one.

    `added` holds the paths the pull request adds below changes/, relative to `root`.
    """
    errors: list[str] = []
    valid = 0
    for path in added:
        match = FRAGMENT.fullmatch(path)
        if match is None:
            errors.append(f"{path} is not named changes/<pull request number>.<type>.md.")
        elif match[2] not in TYPES:
            errors.append(f"{path} has the unknown type {match[2]}; use feature, fix, breaking or internal.")
        elif int(match[1]) != pull_request:
            errors.append(f"{path} names pull request {match[1]}, but this is pull request {pull_request}.")
        elif not (root / path).read_text(encoding="utf-8").strip():
            errors.append(f"{path} is empty; write one or two sentences for users.")
        else:
            valid += 1
    if not valid:
        errors.append(
            f"Add a changelog fragment changes/{pull_request}.<type>.md, with the type feature, fix, breaking or "
            "internal, that says in one or two sentences what changes for users."
        )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check the changelog fragments a pull request adds; reads the added paths from standard input."
    )
    parser.add_argument("--pull-request", type=int, required=True)
    args = parser.parse_args()
    added = [line.strip() for line in sys.stdin if line.strip()]
    errors = fragment_errors(args.pull_request, added, Path.cwd())
    for error in errors:
        print(f"::error::{error}")
    if not errors:
        print(f"Found {', '.join(added)}.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
