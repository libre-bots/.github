from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import invert_logos
from invert_logos import inverted, write_test_logos

LOGO = '<svg><rect fill="#2c2c2a"/><path id="Head" fill="#F1EFE8" stroke="#ef9f27"/></svg>'


def test_inverts_every_paint_colour() -> None:
    assert inverted(LOGO) == '<svg><rect fill="#d3d3d5"/><path id="Head" fill="#0e1017" stroke="#1060d8"/></svg>'


def test_inverting_twice_gives_the_colours_back() -> None:
    assert inverted(inverted(LOGO)) == LOGO.replace("#F1EFE8", "#f1efe8")


@pytest.mark.parametrize(
    "drawing",
    [
        '<use xlink:href="#abcdef"/>',
        '<rect fill="url(#abcdef)"/>',
        '<rect fill="#abc"/>',
        '<rect id="c0ffee" fill="none"/>',
        "<title>#123456</title>",
    ],
)
def test_leaves_what_is_not_a_six_digit_paint_colour(drawing: str) -> None:
    assert inverted(drawing) == drawing


def test_inverts_colours_in_a_style_attribute() -> None:
    assert inverted('<rect style="fill:#000000;stroke: #ffffff"/>') == '<rect style="fill:#ffffff;stroke: #000000"/>'


def test_writes_a_test_logo_next_to_every_logo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("org", "starboard"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "logo.svg").write_text(LOGO, encoding="utf-8")
    (tmp_path / "shared").mkdir()
    commands = []

    def render(command: list[str], **_: object) -> subprocess.CompletedProcess[bytes]:
        commands.append(command)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(invert_logos.subprocess, "run", render)

    written = write_test_logos(tmp_path)

    assert written == [tmp_path / "org" / "logo-test.svg", tmp_path / "starboard" / "logo-test.svg"]
    assert all(path.read_text(encoding="utf-8") == inverted(LOGO) for path in written)
    assert commands == [
        ["vectorcraft-cli", "convert", str(path), str(path.with_suffix(".png")), "--scale", "1"] for path in written
    ]
