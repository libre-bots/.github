#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

PAINT = re.compile(r'((?:fill|stroke|stop-color|flood-color|color)\s*[=:]\s*"?)#([0-9a-fA-F]{6})\b')


def inverted(drawing: str) -> str:
    """The SVG text with every six-digit hex colour of a paint attribute replaced by its inverse."""
    return PAINT.sub(
        lambda paint: paint[1] + "#" + "".join(f"{255 - int(paint[2][i : i + 2], 16):02x}" for i in (0, 2, 4)),
        drawing,
    )


def write_test_logos(brand: Path) -> list[Path]:
    """Write logo-test.svg and logo-test.png next to every logo.svg one folder below `brand`.

    The PNG is rendered by `vectorcraft-cli`, as every other export is. Returns the SVG files written.
    """
    written = []
    for logo in sorted(brand.glob("*/logo.svg")):
        test = logo.with_name("logo-test.svg")
        test.write_text(inverted(logo.read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run(
            ["vectorcraft-cli", "convert", str(test), str(test.with_suffix(".png")), "--scale", "1"],
            check=True,
            capture_output=True,
        )
        written.append(test)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Write the test version of every logo: the same drawing with every colour inverted."
    )
    parser.add_argument("brand", nargs="?", default="brand", type=Path, help="the brand folder (default: brand)")
    for path in write_test_logos(parser.parse_args().brand):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
