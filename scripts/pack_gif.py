#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow==13.0.0", "numpy==2.5.5"]
# ///
from __future__ import annotations

import argparse
import os
import re
import struct
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from PIL import Image

BAYER = np.array(
    [
        [0, 32, 8, 40, 2, 34, 10, 42],
        [48, 16, 56, 24, 50, 18, 58, 26],
        [12, 44, 4, 36, 14, 46, 6, 38],
        [60, 28, 52, 20, 62, 30, 54, 22],
        [3, 35, 11, 43, 1, 33, 9, 41],
        [51, 19, 59, 27, 49, 17, 57, 25],
        [15, 47, 7, 39, 13, 45, 5, 37],
        [63, 31, 55, 23, 61, 29, 53, 21],
    ]
)
LUMA = np.array([0.299, 0.587, 0.114], np.float32)
COLOURS = 255
TRANSPARENT = 255
KEEP_SHARE = 0.0025
SNAP = 2
DRIFT = 2
SMOOTH_STEP = 3
SMOOTH_WEIGHT = 7
CANDIDATES = 8
GAIN = 0.09


def pack(frames: Sequence[Image.Image], fps: float = 25.0, keep: Sequence[tuple[int, int, int]] = ()) -> bytes:
    """Return an animated GIF of `frames` that plays at `fps` and loops forever, with the colours in `keep` exact.

    Raises ValueError for frames that differ in size or are not fully opaque, for a colour in `keep` that is not
    three integers from 0 to 255, and for a frame rate a GIF cannot store.
    """
    keep = _colours_to_keep(keep)
    if not frames:
        raise ValueError("no frames")
    delays: list[int] = []
    # outside these bounds no delay fits anyway, and nan, inf or a tiny rate would break the division
    if 0.0015 < fps <= 100:
        delays = [round((n + 1) * 100 / fps) - round(n * 100 / fps) for n in range(len(frames))]
    if not delays or not all(1 <= delay <= 65535 for delay in delays):
        raise ValueError(
            f"a GIF plays from 0.0016 to 100 frames a second, not {fps}: "
            "it stores each frame's time in whole hundredths of a second, from 1 to 65535"
        )
    if len({frame.size for frame in frames}) > 1:
        raise ValueError("frames differ in size")
    for number, frame in enumerate(frames):
        if not _is_opaque(frame):
            raise ValueError(f"frame {number} has pixels that are not fully opaque")
    pixels = np.stack([np.asarray(frame.convert("RGB")) for frame in frames])
    count, height, width, _ = pixels.shape
    packed = (pixels[..., 0].astype(np.uint32) << 16) | (pixels[..., 1].astype(np.uint32) << 8) | pixels[..., 2]
    unique, inverse = np.unique(packed, return_inverse=True)
    inverse = inverse.reshape(count, height, width).astype(np.int32)
    del packed
    colours = np.stack([unique >> 16, (unique >> 8) & 255, unique & 255], 1).astype(np.uint8)

    counts = np.zeros(len(colours))
    weights = np.zeros(len(colours))
    for frame, index in zip(pixels, inverse, strict=True):
        signed = frame.astype(np.int16)
        contrast = np.zeros((height, width), np.int16)
        contrast[:, :-1] = np.abs(np.diff(signed, axis=1)).max(-1)
        contrast[:-1] = np.maximum(contrast[:-1], np.abs(np.diff(signed, axis=0)).max(-1))
        counts += np.bincount(index.ravel(), minlength=len(colours))
        # banding shows in smooth gradients, so they get a denser palette than detail does
        smooth = np.where(contrast <= SMOOTH_STEP, SMOOTH_WEIGHT, 1)
        weights += np.bincount(index.ravel(), weights=smooth.ravel(), minlength=len(colours))
    palette = choose_palette(colours, counts, weights, keep)
    table = dither_table(colours, palette)
    flat = table[:, 0] == table[:, -1]

    threshold = np.tile(BAYER, (height // 8 + 1, width // 8 + 1))[:height, :width]
    out = bytearray(b"GIF89a")
    out += struct.pack("<HHBBB", width, height, 0xF7, 0, 0)
    out += np.pad(palette, ((0, 256 - len(palette)), (0, 0))).tobytes()
    out += b"\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00"
    shown = table[inverse[0], threshold]
    drawn_for = pixels[0].astype(np.int16)
    # the first lap only warms up, so frame 0 carries on from the last frame without a jump at the loop
    for step in range(1, 2 * count):
        frame, index = pixels[step % count], inverse[step % count]
        wanted = table[index, threshold]
        # measured against the colour a pixel was drawn for, so noise cannot flicker and drift cannot pile up
        redraw = (np.abs(frame - drawn_for).max(-1) > DRIFT) | flat[index]
        drawn_for[redraw] = frame[redraw]
        changed = redraw & (wanted != shown)
        shown[changed] = wanted[changed]
        if step < count:
            continue
        if step == count:
            box, stored, flags = (0, 0, width, height), shown, 0
        else:
            rows, columns = np.nonzero(changed)
            if len(rows):
                box = (int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1)
            else:
                box = (0, 0, 1, 1)
            stored = np.where(changed, wanted, TRANSPARENT).astype(np.uint8)[box[1] : box[3], box[0] : box[2]]
            flags = 1
        left, top, right, bottom = box
        out += struct.pack("<BBBBHBB", 0x21, 0xF9, 4, (1 << 2) | flags, delays[step - count], TRANSPARENT, 0)
        out += struct.pack("<BHHHHB", 0x2C, left, top, right - left, bottom - top, 0)
        data = lzw(np.ascontiguousarray(stored).tobytes())
        out += b"\x08" + b"".join(bytes([len(data[i : i + 255])]) + data[i : i + 255] for i in range(0, len(data), 255))
        out += b"\x00"
    out += b"\x3b"
    return bytes(out)


def choose_palette(
    colours: NDArray[np.uint8],
    counts: NDArray[np.float64],
    weights: NDArray[np.float64],
    keep: Sequence[tuple[int, int, int]] = (),
    size: int = COLOURS,
) -> NDArray[np.uint8]:
    """Return at most `size` RGB colours for `colours` (N x 3) seen `counts` times.

    The colours in `keep` and every colour that covers at least KEEP_SHARE of all pixels are kept exactly, and count
    against `size`; k-means over `weights` picks the rest.
    """
    named = np.unique(np.array(_colours_to_keep(keep), np.uint8).reshape(-1, 3), axis=0)
    if len(named) > size:
        raise ValueError(f"at most {size} colours can be kept, not {len(named)}")
    code = np.array([65536, 256, 1])
    is_named = np.isin(colours.astype(np.int64) @ code, named.astype(np.int64) @ code)
    if len(named) + np.count_nonzero(~is_named) <= size:
        return np.concatenate([named, colours[~is_named]])
    order = np.argsort(-counts, kind="stable")
    frequent = order[(counts[order] >= KEEP_SHARE * counts.sum()) & ~is_named[order]][: size - len(named)]
    kept = np.concatenate([named, colours[frequent]])
    rest = ~is_named
    rest[frequent] = False
    halved = colours[rest].astype(np.int64) >> 1
    slot = np.unique((halved[:, 0] << 14) | (halved[:, 1] << 7) | halved[:, 2], return_inverse=True)[1].ravel()
    mass = np.bincount(slot, weights=weights[rest])
    points = (
        np.stack([np.bincount(slot, weights=weights[rest] * colours[rest, c]) for c in range(3)], 1) / mass[:, None]
    )
    fixed = kept.astype(np.float64)
    wanted = min(size - len(kept), len(points))
    if wanted == 0:
        return kept

    random = np.random.default_rng(0)
    distance = _nearest(points, fixed)[1] if len(fixed) else None
    picked: list[NDArray[np.float64]] = []
    for _ in range(wanted):
        if distance is None:
            pick = int(np.argmax(mass))
        else:
            chance = mass * distance
            if chance.sum() <= 0:
                break
            pick = int(random.choice(len(points), p=chance / chance.sum()))
        spread = ((points - points[pick]) ** 2).sum(1)
        distance = spread if distance is None else np.minimum(distance, spread)
        picked.append(points[pick])
    if not picked:
        return kept
    centres = np.array(picked)
    for _ in range(30):
        owner = _nearest(points, np.concatenate([fixed, centres]))[0] - len(fixed)
        own = owner >= 0
        total = np.bincount(owner[own], weights=mass[own], minlength=len(centres))
        for c in range(3):
            sums = np.bincount(owner[own], weights=mass[own] * points[own, c], minlength=len(centres))
            centres[:, c] = np.where(total > 0, sums / np.maximum(total, 1e-12), centres[:, c])
    return np.concatenate([kept, np.clip(np.round(centres), 0, 255).astype(np.uint8)])


def _nearest(
    points: NDArray[np.float64], centres: NDArray[np.float64]
) -> tuple[NDArray[np.int64], NDArray[np.float64]]:
    owner = np.empty(len(points), np.int64)
    distance = np.empty(len(points))
    lengths = (centres**2).sum(1)
    for start in range(0, len(points), 65536):
        chunk = points[start : start + 65536]
        squared = lengths - 2 * chunk @ centres.T + (chunk**2).sum(1)[:, None]
        owner[start : start + 65536] = squared.argmin(1)
        distance[start : start + 65536] = np.maximum(squared.min(1), 0)
    return owner, distance


def dither_table(colours: NDArray[np.uint8], palette: NDArray[np.uint8]) -> NDArray[np.uint8]:
    """Return for each of `colours` (N x 3) the 64 palette indices an 8 x 8 ordered dither chooses from.

    A colour within SNAP of a palette colour gets that colour 64 times; any other gets a mix whose mean matches it.
    """
    shades = palette.astype(np.float32)
    rank = np.argsort(np.argsort(shades @ LUMA, kind="stable"), kind="stable")
    table = np.empty((len(colours), 64), np.uint8)
    for start in range(0, len(colours), 32768):
        target = colours[start : start + 32768].astype(np.float32)
        near = np.argsort((shades**2).sum(1) - 2 * target @ shades.T, axis=1, kind="stable")[:, :CANDIDATES]
        options = shades[near]
        rows = np.arange(len(target))
        error = np.zeros_like(target)
        picks = np.empty((len(target), 64), np.int64)
        # Thomas Knoll's pattern dither, which mixes any number of palette colours, not just two
        for n in range(64):
            attempt = np.clip(target + error * GAIN, 0, 255)
            picks[:, n] = near[rows, ((options - attempt[:, None, :]) ** 2).sum(-1).argmin(1)]
            error += target - shades[picks[:, n]]
        flat = np.abs(target - shades[near[:, 0]]).max(1) <= SNAP
        picks[flat] = near[flat, :1]
        table[start : start + 32768] = np.take_along_axis(picks, np.argsort(rank[picks], axis=1, kind="stable"), 1)
    return table


def lzw(indices: bytes) -> bytes:
    """Return `indices` (one byte per pixel) compressed the way GIF image data is, with a minimum code size of 8."""
    clear, stop = 256, 257
    size, next_code = 9, 258
    table: dict[int, int] = {}
    out = bytearray()
    bits, count = clear, size
    code = indices[0]
    for pixel in indices[1:]:
        key = (code << 8) | pixel
        found = table.get(key)
        if found is not None:
            code = found
            continue
        bits |= code << count
        count += size
        if next_code == 4096:
            bits |= clear << count
            count += size
            size, next_code = 9, 258
            table.clear()
        else:
            if next_code >= 1 << size:
                size += 1
            table[key] = next_code
            next_code += 1
        while count >= 8:
            out.append(bits & 255)
            bits >>= 8
            count -= 8
        code = pixel
    bits |= code << count
    count += size
    bits |= stop << count
    count += size
    while count > 0:
        out.append(bits & 255)
        bits >>= 8
        count -= 8
    return bytes(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pack a folder of PNG frames into an animated GIF.")
    parser.add_argument("frames", type=Path, help="folder of PNG frames, played in file name order")
    parser.add_argument("output", type=Path, help="GIF to write")
    parser.add_argument("--fps", type=float, default=25.0, help="frames per second (default 25)")
    parser.add_argument(
        "--keep",
        type=_hex_colour,
        action="append",
        default=[],
        metavar="#RRGGBB",
        help="a colour that must stay exact however few pixels have it; may be given several times",
    )
    args = parser.parse_args()
    try:
        paths = sorted(args.frames.glob("*.png"))
        if not paths:
            raise ValueError(f"no PNG frames in {args.frames}")
        frames: list[Image.Image] = []
        for path in paths:
            with Image.open(path) as image:
                if not _is_opaque(image):
                    raise ValueError(f"{path.name} has pixels that are not fully opaque")
                frame = image.convert("RGB")
            if frames and frame.size != frames[0].size:
                first = frames[0]
                raise ValueError(
                    f"{path.name} is {frame.width} x {frame.height} pixels, "
                    f"but {paths[0].name} is {first.width} x {first.height}"
                )
            frames.append(frame)
        data = pack(frames, args.fps, args.keep)
        descriptor, name = tempfile.mkstemp(prefix=f".{args.output.name}.", suffix=".part", dir=args.output.parent)
        staging = Path(name)
        try:
            with os.fdopen(descriptor, "wb") as file:
                file.write(data)
            # mkstemp makes the file private; the GIF gets the mode any newly written file would get
            umask = os.umask(0)
            os.umask(umask)
            staging.chmod(0o666 & ~umask)
            staging.replace(args.output)
        finally:
            staging.unlink(missing_ok=True)
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"{args.output}: {len(frames)} frames, {len(data) / 1e6:.2f} MB")
    return 0


def _hex_colour(text: str) -> tuple[int, int, int]:
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
        raise argparse.ArgumentTypeError(f"not a colour like #2c2c2a: {text}")
    return int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16)


def _colours_to_keep(keep: Sequence[tuple[int, int, int]]) -> list[tuple[int, int, int]]:
    for colour in keep:
        if len(colour) != 3 or any(value not in range(256) for value in colour):
            raise ValueError(f"a colour to keep is three integers from 0 to 255, not {colour!r}")
    return [(int(red), int(green), int(blue)) for red, green, blue in keep]


def _is_opaque(image: Image.Image) -> bool:
    return not image.has_transparency_data or bool(np.asarray(image.convert("RGBA"))[..., 3].min() == 255)


if __name__ == "__main__":
    sys.exit(main())
