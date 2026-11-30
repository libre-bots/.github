from __future__ import annotations

import io
import math
import os
import re
import resource
import signal
import struct
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest
from numpy.typing import NDArray
from PIL import Image, ImageSequence

sys.path.insert(0, str(Path(__file__).parent))

from pack_gif import choose_palette, dither_table, lzw, pack

SCRIPT = Path(__file__).parent / "pack_gif.py"
TIMEOUT = 60
BODY = (241, 239, 232)
EYE = (44, 44, 42)
WIDTH, HEIGHT, FRAMES = 96, 64, 12


def test_flat_colours_are_kept_exactly() -> None:
    frames = _decode(pack(_animation()))
    assert (frames[:, 30:40, 24:72] == BODY).all()
    assert (frames[:, 8:40, 40:56] == BODY).all()
    assert (frames[:, 16:28, 32:38] == EYE).all()
    assert (frames[:, 16:28, 58:64] == EYE).all()


def test_still_parts_stay_still() -> None:
    frames = _decode(pack(_animation()))
    assert (frames[:, :48] == frames[0, :48]).all()


def test_loop_has_no_jump_where_last_and_first_frame_match() -> None:
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    background = np.stack([40 + x, 60 + 2 * y, 200 - x // 2 - y], -1)
    frames = [Image.fromarray((background + shift).astype(np.uint8)) for shift in (1, 3, 3, 1)]
    shown = _decode(pack(frames))
    assert (shown[1] != shown[0]).any()
    assert (shown[-1] == shown[0]).all()


def test_unchanged_pixels_are_not_stored() -> None:
    boxes = [box for _, _, box in _frame_headers(pack(_animation()))]
    assert boxes[0] == (0, 0, WIDTH, HEIGHT)
    for _, top, width, height in boxes[1:]:
        assert top >= 48
        assert width * height <= WIDTH * 16


def test_first_frame_is_complete_and_later_frames_see_through() -> None:
    headers = _frame_headers(pack(_animation()))
    assert not headers[0][0] & 1
    assert all(flags & 1 for flags, _, _ in headers[1:])


def test_frame_count_timing_and_loop() -> None:
    data = pack(_animation())
    assert _durations(data) == [40] * FRAMES
    assert Image.open(io.BytesIO(data)).info["loop"] == 0


@pytest.mark.parametrize(
    ("fps", "delays"),
    [(25, [4] * 6), (30, [3, 4, 3, 3, 4, 3]), (12.5, [8] * 6), (50, [2] * 6), (100, [1] * 6)],
)
def test_delays_follow_the_frame_rate(fps: float, delays: list[int]) -> None:
    headers = _frame_headers(pack(_animation()[:6], fps))
    assert [delay for _, delay, _ in headers] == delays


def test_same_frames_give_same_bytes() -> None:
    assert pack(_animation()) == pack(_animation())


def test_few_colours_are_stored_losslessly() -> None:
    rng = np.random.default_rng(1)
    colours = rng.integers(0, 256, (200, 3), dtype=np.uint8)
    noise = colours[rng.integers(0, 200, (120, 200))]
    assert (_decode(pack([Image.fromarray(noise)]))[0] == noise).all()


def test_gradient_does_not_collapse_into_bands() -> None:
    y, x = np.mgrid[0:256, 0:256]
    gradient = np.stack([x, y, (x + y) // 2], -1).astype(np.uint8)
    shown = _decode(pack([Image.fromarray(gradient)]))[0].astype(float)
    blocks = shown.reshape(32, 8, 32, 8, 3).mean((1, 3))
    truth = gradient.astype(float).reshape(32, 8, 32, 8, 3).mean((1, 3))
    assert np.abs(blocks - truth).mean() < 1.5
    assert (np.diff(blocks[:, :, 0], axis=1) > 0).all()
    assert (np.diff(blocks[:, :, 1], axis=0) > 0).all()


def test_palette_keeps_frequent_colours_exactly() -> None:
    rng = np.random.default_rng(2)
    colours = np.concatenate([np.array([BODY, EYE], np.uint8), rng.integers(0, 256, (3000, 3), dtype=np.uint8)])
    counts = np.concatenate([[50000.0, 3000.0], np.ones(3000)])
    palette = choose_palette(colours, counts, counts)
    assert len(palette) <= 255
    assert (palette == BODY).all(1).any()
    assert (palette == EYE).all(1).any()


def test_dither_only_where_needed() -> None:
    palette = np.array([[0, 0, 0], [100, 100, 100]], np.uint8)
    table = dither_table(np.array([[1, 1, 1], [100, 100, 98], [50, 50, 50]], np.uint8), palette)
    assert (table[0] == 0).all()
    assert (table[1] == 1).all()
    assert sorted(set(table[2].tolist())) == [0, 1]
    assert abs(table[2].mean() - 0.5) <= 1 / 64


@pytest.mark.parametrize("size", [1, 2, 300, 120_000])
def test_lzw_round_trips_through_a_gif_decoder(size: int) -> None:
    rng = np.random.default_rng(size)
    indices = rng.integers(0, 256, size, dtype=np.uint8)
    indices[size // 2 :] = 7
    width = min(size, 1000)
    data = lzw(indices.tobytes())
    blocks = b"".join(bytes([len(data[i : i + 255])]) + data[i : i + 255] for i in range(0, len(data), 255))
    gif = (
        b"GIF89a"
        + struct.pack("<HHBBB", width, size // width, 0xF7, 0, 0)
        + bytes(range(256)) * 3
        + struct.pack("<BHHHHB", 0x2C, 0, 0, width, size // width, 0)
        + b"\x08"
        + blocks
        + b"\x00\x3b"
    )
    assert np.array_equal(np.asarray(Image.open(io.BytesIO(gif))).ravel(), indices)


def test_cli_writes_a_gif(tmp_path: Path) -> None:
    for index, frame in enumerate(_animation()[:4]):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    _run_pack_gif(tmp_path, out, "--fps", "25", check=True)
    assert len(_durations(out.read_bytes())) == 4


def test_cli_fails_without_frames(tmp_path: Path) -> None:
    result = _run_pack_gif(tmp_path, tmp_path / "out.gif")
    assert result.returncode == 1
    assert "no PNG frames" in result.stderr


def test_kept_colour_stays_exact_however_small() -> None:
    shown = _decode(pack(_gradient_with_patch(), keep=[EYE]))
    assert (shown[:, 60:62, 60:62] == EYE).all()


def test_kept_colour_that_no_frame_has_is_harmless() -> None:
    assert _durations(pack(_animation(), keep=[(1, 2, 3)])) == [40] * FRAMES


def test_cli_keeps_the_named_colours(tmp_path: Path) -> None:
    frames = _gradient_with_patch()
    for index, frame in enumerate(frames):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    _run_pack_gif(tmp_path, out, "--keep", "#2c2c2a", check=True)
    assert out.read_bytes() == pack(frames, keep=[(44, 44, 42)])


@pytest.mark.parametrize("colour", ["red", "#2c2c2", "#2c2c2g", "2c2c2a"])
def test_cli_rejects_a_colour_that_is_not_hex(tmp_path: Path, colour: str) -> None:
    _animation()[0].save(tmp_path / "f_00000.png")
    out = tmp_path / "out.gif"
    result = _run_pack_gif(tmp_path, out, "--keep", colour)
    assert result.returncode == 2
    assert "not a colour" in result.stderr
    assert not out.exists()


def test_cli_fails_when_frames_differ_in_size(tmp_path: Path) -> None:
    frames = _animation()[:3]
    frames[2] = frames[2].resize((WIDTH // 2, HEIGHT // 2))
    for index, frame in enumerate(frames):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    result = _run_pack_gif(tmp_path, out)
    assert result.returncode != 0
    assert "f_00002.png" in result.stderr
    assert not out.exists()


def test_cli_keeps_an_existing_output_when_writing_fails(tmp_path: Path) -> None:
    for index, frame in enumerate(_animation()[:4]):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    out.write_bytes(b"GIF89a, an earlier export")
    result = _run_pack_gif(
        tmp_path,
        out,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        preexec_fn=_limit_file_size,
    )
    assert result.returncode != 0
    assert out.read_bytes() == b"GIF89a, an earlier export"
    assert sorted(path.name for path in tmp_path.iterdir() if not path.name.startswith("f_")) == ["out.gif"]


@pytest.mark.parametrize("colour", [(256, 0, 0), (0, -1, 0), (1, 2, 3, 4, 5, 6), (1, 2)])
def test_pack_rejects_a_colour_to_keep_that_is_not_three_bytes(colour: tuple[int, int, int]) -> None:
    with pytest.raises(ValueError, match=re.escape(repr(colour))):
        pack(_animation()[:2], keep=[colour])


def test_pack_refuses_a_frame_that_is_not_opaque() -> None:
    frames = _animation()[:3]
    frames[1] = _with_a_hole(frames[1])
    with pytest.raises(ValueError, match="frame 1 "):
        pack(frames)


def test_cli_refuses_a_frame_that_is_not_opaque(tmp_path: Path) -> None:
    frames = _animation()[:3]
    frames[1] = _with_a_hole(frames[1])
    for index, frame in enumerate(frames):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    result = _run_pack_gif(tmp_path, out)
    assert result.returncode != 0
    assert "f_00001.png" in result.stderr
    assert not out.exists()


def test_opaque_frames_with_an_alpha_channel_are_fine() -> None:
    frames = _animation()[:3]
    assert pack([frame.convert("RGBA") for frame in frames]) == pack(frames)


@pytest.mark.parametrize("failing", [False, True])
def test_cli_leaves_a_file_named_like_a_staging_file_alone(tmp_path: Path, failing: bool) -> None:
    for index, frame in enumerate(_animation()[:4]):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    unrelated = tmp_path / "out.gif.part"
    unrelated.write_bytes(b"someone else's file")
    result = _run_pack_gif(
        tmp_path,
        out,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        preexec_fn=_limit_file_size if failing else None,
    )
    assert (result.returncode != 0) == failing
    assert unrelated.read_bytes() == b"someone else's file"
    left = sorted(path.name for path in tmp_path.iterdir() if not path.name.startswith("f_"))
    assert left == (["out.gif.part"] if failing else ["out.gif", "out.gif.part"])


@pytest.mark.parametrize("fps", [150.0, 0.0001, math.inf, math.nan, 0.0, -25.0])
def test_pack_refuses_a_frame_rate_a_gif_cannot_store(fps: float) -> None:
    with pytest.raises(ValueError, match="from 0.0016 to 100 frames a second"):
        pack(_animation()[:6], fps)


@pytest.mark.parametrize("fps", ["0.0001", "inf", "nan", "150"])
def test_cli_refuses_a_frame_rate_a_gif_cannot_store(tmp_path: Path, fps: str) -> None:
    for index, frame in enumerate(_animation()[:4]):
        frame.save(tmp_path / f"f_{index:05d}.png")
    out = tmp_path / "out.gif"
    result = _run_pack_gif(tmp_path, out, "--fps", fps)
    assert result.returncode == 1
    assert "from 0.0016 to 100 frames a second" in result.stderr
    assert "Traceback" not in result.stderr
    assert not out.exists()


def test_declared_packages_match_the_ci_command() -> None:
    header = re.search(r"^# /// script$(.*?)^# ///$", SCRIPT.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)
    assert header is not None, "pack_gif.py has no inline script metadata"
    ci = (SCRIPT.parent.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    pin = re.compile(r"\b(pillow|numpy)==([0-9][0-9A-Za-z.]*)")
    declared, tested = set(pin.findall(header[1])), set(pin.findall(ci))
    assert sorted(name for name, _ in declared) == ["numpy", "pillow"]
    assert declared == tested, "move the versions in pack_gif.py's header and in ci.yml's test command together"


def _animation() -> list[Image.Image]:
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    background = np.stack([40 + x, 60 + 2 * y, 200 - x // 2 - y], -1).astype(np.uint8)
    frames: list[Image.Image] = []
    for index in range(FRAMES):
        frame = background.copy()
        frame[8:40, 24:72] = BODY
        frame[16:28, 32:38] = EYE
        frame[16:28, 58:64] = EYE
        frame[52:58, 4 + 7 * index : 10 + 7 * index] = (255, 255, 255)
        frames.append(Image.fromarray(frame))
    return frames


def _gradient_with_patch() -> list[Image.Image]:
    y, x = np.mgrid[0:128, 0:128]
    frames: list[Image.Image] = []
    for shift in range(3):
        frame = np.stack([x, y, (x + y) // 2 + shift], -1).astype(np.uint8)
        frame[60:62, 60:62] = EYE
        frames.append(Image.fromarray(frame))
    return frames


def _with_a_hole(frame: Image.Image) -> Image.Image:
    holed = frame.convert("RGBA")
    holed.putpixel((5, 5), (0, 0, 0, 0))
    return holed


def _limit_file_size() -> None:
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))


def _run_pack_gif(
    *arguments: str | Path,
    check: bool = False,
    env: dict[str, str] | None = None,
    preexec_fn: Callable[[], None] | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, arguments)],
        capture_output=True,
        text=True,
        check=check,
        env=env,
        preexec_fn=preexec_fn,
        timeout=TIMEOUT,
    )


def _decode(data: bytes) -> NDArray[np.uint8]:
    return np.stack(
        [np.asarray(frame.convert("RGB")) for frame in ImageSequence.Iterator(Image.open(io.BytesIO(data)))]
    )


def _durations(data: bytes) -> list[int]:
    return [frame.info["duration"] for frame in ImageSequence.Iterator(Image.open(io.BytesIO(data)))]


def _frame_headers(data: bytes) -> list[tuple[int, int, tuple[int, int, int, int]]]:
    position = 13 + 3 * 256
    headers: list[tuple[int, int, tuple[int, int, int, int]]] = []
    flags, delay = 0, 0
    while data[position] != 0x3B:
        if data[position] == 0x21:
            if data[position + 1] == 0xF9:
                flags, delay = data[position + 3], struct.unpack_from("<H", data, position + 4)[0]
            position += 2
        else:
            box = struct.unpack_from("<HHHH", data, position + 1)
            headers.append((flags, delay, box))
            position += 11
        while data[position]:
            position += data[position] + 1
        position += 1
    return headers
