#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple

HEADING = re.compile(r"^## (\S+) \(\d{4}-\d{2}-\d{2}\)$", re.MULTILINE)
ANY_HEADING = re.compile(r"^## ", re.MULTILINE)
DEPENDENCY_LINE = re.compile(r"(No|[1-9][0-9]*) dependency updates?\.")


class Section(NamedTuple):
    version: str
    start: int
    body_start: int
    end: int


def _sections(text: str) -> list[Section]:
    sections: list[Section] = []
    for heading in HEADING.finditer(text):
        following = ANY_HEADING.search(text, heading.end())
        end = following.start() if following else len(text)
        sections.append(Section(heading[1], heading.start(), heading.end(), end))
    return sections


def top_version(text: str) -> str | None:
    """The version of the newest section of a changelog, None when it has none."""
    sections = _sections(text)
    return sections[0].version if sections else None


def section(text: str, version: str) -> str:
    """The text of a version's section without its heading."""
    for found in _sections(text):
        if found.version == version:
            return text[found.body_start : found.end].strip()
    raise ValueError(f"CHANGELOG.md has no section for {version}")


def dependency_line(count: int) -> str:
    """The closing line of a section that counts the dependency updates since the last release."""
    if count == 0:
        return "No dependency updates."
    return f"{count} dependency update{'' if count == 1 else 's'}."


def dependency_updates(text: str, version: str) -> int:
    """The number of dependency updates the closing line of a version's section counts."""
    match = DEPENDENCY_LINE.fullmatch(section(text, version).rpartition("\n")[2])
    if match is None:
        raise ValueError(f"the section of {version} does not end with a dependency line")
    return 0 if match[1] == "No" else int(match[1])


def completed(text: str, version: str, dependency_updates: int) -> str:
    """The changelog with the dependency line added to a version's section.

    A final release also drops the sections of its release candidates, whose entries it repeats.
    """
    target = next((found for found in _sections(text) if found.version == version), None)
    if target is None:
        raise ValueError(f"CHANGELOG.md has no section for {version}")
    body = text[target.body_start : target.end]
    kept = body.rstrip()
    text = (
        text[: target.body_start]
        + f"{kept}\n\n{dependency_line(dependency_updates)}"
        + (body[len(kept) :] or "\n")
        + text[target.end :]
    )
    if "-" in version:
        return text
    candidate = re.compile(rf"{re.escape(version)}-rc\.[1-9][0-9]*")
    for found in reversed(_sections(text)):
        if candidate.fullmatch(found.version):
            text = text[: found.start] + text[found.end :]
    return text.rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Read and complete the CHANGELOG.md that towncrier writes.")
    commands = parser.add_subparsers(dest="command", required=True)
    top = commands.add_parser("top-version", help="print the version of the newest section, nothing when there is none")
    top.add_argument("file", help="the changelog, - for standard input")
    show = commands.add_parser("section", help="print the text of a version's section")
    show.add_argument("--version", required=True)
    show.add_argument("file", type=Path)
    updates = commands.add_parser("dependency-updates", help="print the count of a version's dependency line")
    updates.add_argument("--version", required=True)
    updates.add_argument("file", type=Path)
    complete = commands.add_parser("complete", help="add the dependency line and drop the candidates' sections")
    complete.add_argument("--version", required=True)
    complete.add_argument("--dependency-updates", type=int, required=True)
    complete.add_argument("file", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "top-version":
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            print(top_version(text) or "")
        elif args.command == "section":
            print(section(args.file.read_text(encoding="utf-8"), args.version))
        elif args.command == "dependency-updates":
            print(dependency_updates(args.file.read_text(encoding="utf-8"), args.version))
        else:
            text = args.file.read_text(encoding="utf-8")
            args.file.write_text(completed(text, args.version, args.dependency_updates), encoding="utf-8")
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
