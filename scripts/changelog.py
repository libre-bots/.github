#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import NamedTuple

HEADING = re.compile(r"^## (\S+) \(\d{4}-\d{2}-\d{2}\)$", re.MULTILINE)
ANY_HEADING = re.compile(r"^## ", re.MULTILINE)
SEPARATOR = re.compile(r"^---$\s*\Z", re.MULTILINE)
DEPENDENCY_LINE = re.compile(r"(No|[1-9][0-9]*) dependency updates?\.")
TOWNCRIER_TABLE = re.compile(r"^\[tool\.towncrier\][ \t]*(#.*)?$", re.MULTILINE)


class Section(NamedTuple):
    version: str
    start: int
    body_start: int
    body_end: int
    end: int


def _sections(text: str) -> list[Section]:
    sections: list[Section] = []
    for heading in HEADING.finditer(text):
        following = ANY_HEADING.search(text, heading.end())
        end = following.start() if following else len(text)
        separator = SEPARATOR.search(text, heading.end(), end)
        body_end = separator.start() if separator else end
        sections.append(Section(heading[1], heading.start(), heading.end(), body_end, end))
    return sections


def top_version(text: str) -> str | None:
    """The version of the newest section of a changelog, None when it has none."""
    sections = _sections(text)
    return sections[0].version if sections else None


def section(text: str, version: str) -> str:
    """The text of a version's section without its heading and the separator that ends it."""
    for found in _sections(text):
        if found.version == version:
            return text[found.body_start : found.body_end].strip()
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
    """The changelog with the dependency line added before the separator that ends a version's section.

    A final release also drops the sections of its release candidates, whose entries it repeats.
    """
    target = next((found for found in _sections(text) if found.version == version), None)
    if target is None:
        raise ValueError(f"CHANGELOG.md has no section for {version}")
    if target.body_end == target.end:
        raise ValueError(f"the section of {version} does not end with ---; towncrier did not use the shared template")
    kept = text[target.body_start : target.body_end].rstrip()
    text = text[: target.body_start] + f"{kept}\n\n{dependency_line(dependency_updates)}\n\n" + text[target.body_end :]
    if "-" in version:
        return text
    candidate = re.compile(rf"{re.escape(version)}-rc\.[1-9][0-9]*")
    for found in reversed(_sections(text)):
        if candidate.fullmatch(found.version):
            text = text[: found.start] + text[found.end :]
    return text.rstrip() + "\n"


def towncrier_config(text: str, template: str) -> str:
    """The towncrier configuration with `template` as its template.

    Raises ValueError when the configuration names a template of its own or has no [tool.towncrier] table.
    """
    if "template" in tomllib.loads(text).get("tool", {}).get("towncrier", {}):
        raise ValueError("towncrier.toml names a template, but the release writes CHANGELOG.md with the shared one")
    table = TOWNCRIER_TABLE.search(text)
    if table is None:
        raise ValueError("towncrier.toml has no [tool.towncrier] table")
    return f"{text[: table.end()]}\ntemplate = {json.dumps(template, ensure_ascii=False)}{text[table.end() :]}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Point towncrier at the shared template, and read and complete the CHANGELOG.md it writes."
    )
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
    config = commands.add_parser("towncrier-config", help="print a towncrier configuration with the shared template")
    config.add_argument("--template", required=True)
    config.add_argument("file", type=Path)
    args = parser.parse_args()

    try:
        if args.command == "top-version":
            text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
            print(top_version(text) or "")
        elif args.command == "section":
            print(section(args.file.read_text(encoding="utf-8"), args.version))
        elif args.command == "dependency-updates":
            print(dependency_updates(args.file.read_text(encoding="utf-8"), args.version))
        elif args.command == "towncrier-config":
            print(towncrier_config(args.file.read_text(encoding="utf-8"), args.template), end="")
        else:
            text = args.file.read_text(encoding="utf-8")
            args.file.write_text(completed(text, args.version, args.dependency_updates), encoding="utf-8")
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
