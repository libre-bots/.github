from __future__ import annotations

import base64
import binascii
import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

import pytest
from PIL import Image, ImageSequence

ROOT = Path(__file__).parent.parent
ORG = ROOT / "brand" / "org"
SEASONS = ("spring", "summer", "autumn", "winter")
ICONS = {"icon.gif": (230, 20)} | {f"icon-{season}.gif": (150, 40) for season in SEASONS}
ABSOLUTE = re.compile(r"^(?:/(?![/*])|~/|[a-z]:[\\/]|\\\\|file:)|/Users/|/home/|[a-z]:\\Users\\|file://", re.IGNORECASE)
PERSONAL = ("author", "authorTitle", "copyrightNotice", "copyrightUrl")
EMOJI_FOLDERS = sorted([ROOT / "brand" / "emojis", *(ROOT / "brand").glob("*/emojis")])
EMOJIS = sorted(path for folder in EMOJI_FOLDERS for path in folder.glob("*.png"))
# Discord's limits for an application emoji
EMOJI_NAME = re.compile(r"[a-z0-9_]{2,23}")
EMOJI_BYTES = 256 * 1024


def problems(project: Path) -> list[str]:
    """Return one sentence for each thing in the project file that must not be committed, none when it is clean.

    Any project: not plain JSON; a filled author or copyright field; a string that starts like an absolute path or
    a file URL, or names a home folder; a string that `is_image`.
    An EffectCraft project also: a picture not named as assets/NAME, a picture that is missing, and anything in its
    assets folder that it does not name, apart from .DS_Store.
    """
    try:
        data = json.loads(project.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return [f"{project.name} is not plain JSON."]
    found: list[str] = []
    absolute: set[str] = set()
    pictures: set[str] = set()
    stack: list[dict[str, Any] | list[Any] | str | float | None] = [data]
    while stack:
        value = stack.pop()
        if isinstance(value, dict):
            found += [
                f"{project.name} has the {key} field filled in: {value[key]}." for key in PERSONAL if value.get(key)
            ]
            if project.suffix == ".ecproj" and value.get("type") == "Footage" and "path" in value:
                pictures.add(value["path"])
            stack += value.values()
        elif isinstance(value, list):
            stack += value
        elif isinstance(value, str) and is_image(value):
            found.append(f"{project.name} holds embedded image data in a string of {len(value)} characters.")
        elif isinstance(value, str) and ABSOLUTE.search(value):
            absolute.add(value)
    found += [f"{project.name} contains an absolute path: {path}." for path in sorted(absolute - pictures)]
    if project.suffix != ".ecproj":
        return found
    for path in sorted(pictures):
        if PurePosixPath(path).parent != PurePosixPath("assets"):
            found.append(f"{project.name} names the picture {path} instead of assets/{PureWindowsPath(path).name}.")
        elif not (project.parent / path).is_file():
            found.append(f"{project.name} uses {path}, which is missing.")
    assets = project.parent / "assets"
    # Finder writes .DS_Store into folders it shows, and .gitignore keeps it out
    used = {PureWindowsPath(path).name for path in pictures} | {".DS_Store"}
    stray = sorted(entry.name for entry in assets.iterdir() if entry.name not in used) if assets.is_dir() else []
    found += [f"assets/{name} is not used by {project.name}." for name in stray]
    return found


def is_image(text: str) -> bool:
    """Whether the string is an image: a data URL of an image type, or base64 of a PNG, JPEG, GIF, WebP or SVG."""
    if text[:11].lower() == "data:image/":
        return True
    try:
        start = base64.b64decode(text[:64], validate=True)
        # an SVG's root can follow a declaration, comments and a doctype
        markup = base64.b64decode(text[:4096], validate=True) if start.lstrip().startswith(b"<") else b""
    except (binascii.Error, ValueError):
        return False
    webp = start[:4] == b"RIFF" and start[8:12] == b"WEBP"
    return start.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8")) or webp or b"<svg" in markup


@pytest.mark.parametrize(
    "path",
    [
        "/Users/someone/x/assets/sky.png",
        "/home/someone/x/assets/sky.png",
        "C:\\Users\\someone\\x\\assets\\sky.png",
        "file:///Volumes/art/assets/sky.png",
    ],
)
def test_finds_an_absolute_path_and_a_home_folder(tmp_path: Path, path: str) -> None:
    project = _season(tmp_path, [path], ["sky.png"])
    assert problems(project) == [f"spring.ecproj names the picture {path} instead of assets/sky.png."]


@pytest.mark.parametrize(
    "path",
    [
        "/Volumes/art/assets/sky.png",
        "D:\\Art\\assets\\sky.png",
        "assets\\sky.png",
        "../summer/assets/sky.png",
        "{assets}/sky.png",
    ],
)
def test_finds_a_picture_not_stored_as_assets_name(tmp_path: Path, path: str) -> None:
    path = path.format(assets=tmp_path / "assets")
    project = _season(tmp_path, [path], ["sky.png"])
    assert problems(project) == [f"spring.ecproj names the picture {path} instead of assets/sky.png."]


@pytest.mark.parametrize(
    "path",
    [
        "/Users/someone/Desktop/export",
        "/opt/art/export",
        "/Volumes/x",
        "~/Desktop/export",
        "C:\\Art\\export",
        "c:/Art/export",
        "\\\\server\\art\\export",
        "file:art/export",
        "exported to /home/someone/art",
    ],
)
def test_finds_a_path_anywhere_in_a_project(tmp_path: Path, path: str) -> None:
    project = tmp_path / "spring.vectorcraft"
    layer = {"name": "sky", "export": {"folder": path}}
    project.write_text(json.dumps({"document": {"layers": [layer]}}), encoding="utf-8")
    assert problems(project) == [f"spring.vectorcraft contains an absolute path: {path}."]


def test_finds_a_picture_path_in_an_illustration(tmp_path: Path) -> None:
    project = tmp_path / "spring.vectorcraft"
    picture = {"type": "Footage", "path": "/Volumes/art/sky.png"}
    project.write_text(json.dumps({"document": {"images": {"1": picture}}}), encoding="utf-8")
    assert problems(project) == ["spring.vectorcraft contains an absolute path: /Volumes/art/sky.png."]


@pytest.mark.parametrize("field", ["author", "authorTitle", "copyrightNotice", "copyrightUrl"])
def test_finds_a_filled_author(tmp_path: Path, field: str) -> None:
    project = tmp_path / "spring.vectorcraft"
    metadata = {"author": "", "authorTitle": "", "copyrightStatus": "unknown", "copyrightNotice": "", "created": 1}
    metadata[field] = "Someone"
    project.write_text(json.dumps({"format": "vectorcraft", "document": {"metadata": metadata}}), encoding="utf-8")
    assert problems(project) == [f"spring.vectorcraft has the {field} field filled in: Someone."]


def test_finds_a_project_that_is_not_plain_json(tmp_path: Path) -> None:
    project = tmp_path / "spring.vectorcraft"
    project.write_bytes(b"PK\x03\x04\x14\x00\x08\x00")
    assert problems(project) == ["spring.vectorcraft is not plain JSON."]


def test_finds_a_picture_that_is_missing_and_one_that_is_not_used(tmp_path: Path) -> None:
    project = _season(tmp_path, ["assets/sky.png", "assets/sun.png"], ["sky.png", "moon.png"])
    assert problems(project) == [
        "spring.ecproj uses assets/sun.png, which is missing.",
        "assets/moon.png is not used by spring.ecproj.",
    ]


@pytest.mark.parametrize(
    "data",
    [
        "data:image/png;base64,iVBORw0KGgoAAAANSUhEUg",
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ",
        "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgH",
        "R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAAB",
        "UklGRiQAAABXRUJQVlA4IBgAAAAwAQCdASoBAAEAAwA0",
        "PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAw",
        "PD94bWwgdmVyc2lvbj0iMS4wIj8+PHN2ZyB4bWxucz0i",
        "PD94bWwgdmVyc2lvbj0iMS4wIiBlbmNvZGluZz0iVVRGLTgiIHN0YW5kYWxvbmU9Im5vIj8+CjwhLS0gZHJhd24gYnkgaGFuZCAtLT4KPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciLz4=",
        "data:IMAGE/PNG;base64,iVBORw0KGgoAAAANSUhEUg",
        "data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A",
    ],
)
def test_finds_embedded_image_data(tmp_path: Path, data: str) -> None:
    project = tmp_path / "spring.vectorcraft"
    project.write_text(json.dumps({"document": {"layers": [{"name": "sky", "image": data}]}}), encoding="utf-8")
    assert problems(project) == [f"spring.vectorcraft holds embedded image data in a string of {len(data)} characters."]


@pytest.mark.parametrize(
    "text",
    [
        "data:text/plain,hello",
        "UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAAC",
        "PD94bWwgdmVyc2lvbj0iMS4wIj8+PG5vdGU+aGk8L25v",
        "PD94bWwgdmVyc2lvbj0iMS4wIiBlbmNvZGluZz0iVVRGLTgiIHN0YW5kYWxvbmU9Im5vIj8+Cjxub3RlPm5vdGhpbmcgdG8gc2VlIGhlcmUsIG9ubHkgYSBub3RlPC9ub3RlPg==",
        "iVBOR is not a picture",
    ],
)
def test_leaves_text_that_only_looks_like_image_data(tmp_path: Path, text: str) -> None:
    project = tmp_path / "spring.vectorcraft"
    project.write_text(json.dumps({"document": {"layers": [{"name": text}]}}), encoding="utf-8")
    assert problems(project) == []


def test_a_clean_project_has_no_problems(tmp_path: Path) -> None:
    project = _season(tmp_path, ["assets/sky.png", "assets/sun.png"], ["sky.png", "sun.png", ".DS_Store"])
    illustration = tmp_path / "spring.vectorcraft"
    layers = [
        {"name": "sky / far", "expression": "time / 6"},
        {"name": "branch", "expression": "// sway gently\nvalue + wiggle(1, 2)"},
        {"name": "petal", "expression": "/* sway */ value"},
    ]
    document = {"metadata": {"author": ""}, "layers": layers}
    illustration.write_text(json.dumps({"document": document}), encoding="utf-8")
    assert problems(project) == []
    assert problems(illustration) == []


def test_every_project_under_brand_is_clean() -> None:
    projects = sorted(
        path for suffix in ("ecproj", "vectorcraft", "vcswatches") for path in (ROOT / "brand").rglob(f"*.{suffix}")
    )
    assert projects
    assert [f"{path.relative_to(ROOT)}: {problem}" for path in projects for problem in problems(path)] == []


def test_every_icon_has_its_projects() -> None:
    projects = ["source/icon.ecproj"] + [
        f"source/{season}/{season}.{suffix}" for season in SEASONS for suffix in ("ecproj", "vectorcraft")
    ]
    assert sorted(path.name for path in ORG.glob("icon*")) == sorted(ICONS)
    assert [project for project in projects if not (ORG / project).is_file()] == []


@pytest.mark.parametrize(("name", "frames", "duration"), [(name, *timing) for name, timing in ICONS.items()])
def test_every_icon_is_a_gif_loop_of_the_right_size(name: str, frames: int, duration: int) -> None:
    icon = ORG / name
    assert icon.stat().st_size < 8_000_000
    with Image.open(icon) as image:
        assert image.format == "GIF"
        assert image.size == (512, 512)
        assert image.info["loop"] == 0
        assert [frame.info["duration"] for frame in ImageSequence.Iterator(image)] == [duration] * frames


def test_every_emoji_has_its_project_and_a_name_no_other_emoji_has() -> None:
    assert EMOJIS
    names = [emoji.stem for emoji in EMOJIS]
    assert sorted(name for name in names if names.count(name) > 1) == []
    for folder in EMOJI_FOLDERS:
        projects = sorted(project.stem for project in (folder / "source").glob("*.vectorcraft"))
        assert projects == sorted(emoji.stem for emoji in folder.glob("*.png"))


@pytest.mark.parametrize("emoji", EMOJIS, ids=lambda emoji: str(emoji.relative_to(ROOT)))
def test_every_emoji_is_a_transparent_png_of_128_pixels(emoji: Path) -> None:
    assert EMOJI_NAME.fullmatch(emoji.stem)
    assert emoji.stat().st_size < EMOJI_BYTES
    with Image.open(emoji) as image:
        assert image.format == "PNG"
        assert image.size == (128, 128)
        assert image.mode == "RGBA"
        assert image.getchannel("A").getextrema()[0] == 0


def _season(folder: Path, pictures: list[str], files: list[str]) -> Path:
    (folder / "assets").mkdir()
    for name in files:
        (folder / "assets" / name).write_bytes(b"")
    items = {
        str(number): {"id": number, "name": Path(path).name, "kind": {"type": "Footage", "path": path, "kind": "Still"}}
        for number, path in enumerate(pictures, 1)
    }
    project = folder / "spring.ecproj"
    project.write_text(json.dumps({"savedBy": "0.26.0", "schema": 2, "items": items}, indent=2), encoding="utf-8")
    return project
