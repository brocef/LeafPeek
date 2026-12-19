"""Cuts the pictures of the mouse pointer's hand from recordings, in every form the game draws it, with no picture to start from.

    .venv/bin/python tools/cut_pointer_hand.py [RECORDING ...] [--out FOLDER] [--names NAME,...] [--check] [--any-height] [--jobs N]

With no recordings named, every recording in the data folder is read. It only reads recordings, and writes pictures only into
`--out` (default `leafpeek/builtin/templates/pointer-hand/`), never with `--check`.

That default is in the tree this file is in, so it refuses, whatever its options, when the `leafpeek` it imports is another tree's,
as the shared `.venv`'s is for a Git worktree, and prints the command to run instead (CONTRIBUTING.md, "Commands that rewrite
LeafPeek's own files").

How the hand is found (spec of work item 2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the):

1. Each frame is taken as the engine takes it: when `leafpeek.engine.analysis._scale` says the interface is doubled, every other
   pixel (`pixels[::2, ::2]`), as `analysis._analyse` does. Only frames whose colours are exact are read: doubled ones, and ones
   768 pixels tall (at that height every UI Size draws the interface at its own size). `--any-height` reads every frame that is
   not doubled, for a game known to be set to UI Size Ideal, which never smooths.
2. In each frame, every region of pixels that are not black, joined side by side (so closed all round by black, as the hand's
   outline closes it), of 60 to 700 pixels, at most 30 by 30, at least 2 pixels from the frame's edge, holding white and at
   least 30 pixels of the hand's cream colours (`slots.HAND_CREAMS`). Its picture is the region and the black ring beside it.
3. The pictures are grouped by exact equality. A group is a form when it was seen at 3 or more places (a recording and a place
   in the frame), so that nothing under the pointer is part of it. Groups known not to be the hand (`NOT_THE_HAND`) are left
   out. A group whose inside lies, colours and all, within another form's at a shift of up to 3 pixels, with at least 10 fewer
   pixels, is the hand with something drawn over it (in the Mac's recordings, a small picture of a mouse at its lower right):
   it is a form too, cut together with what is drawn over it (step 4). One with a few fewer is a form of its own.
4. Each form's picture: from up to 300 of its sightings, each pixel's colour where at least 97% of them share it, kept when it
   is in the region, or black and touching it. For the hand with something drawn over it, the pixels where 97% of the
   sightings agree, up to 16 pixels round the region, that join the region side by side through other such pixels: the
   picture drawn over it with its outline; of these, every pixel that is not black, and every black one touching one that is
   not. It is placed in 32 by 32 so that its lowest rows (the back of the hand, the same in every form) sit as near as they
   can to where the most-seen form's do.

It prints each group with its sightings, places, recordings, solid pixels, whether it was kept and why, and one recording,
frame and top left where the 32 by 32 picture appears exactly (for the tests).

`--names` names the forms kept, in the order printed (most seen first); a form that is exactly a picture already in `--out`
keeps that picture's name, and any other is written as `form-<n>.png` for a person to name.

`--check` writes nothing: for each form it says which picture in the folder it is exactly (its inside is the picture's largest
part closed by black, colours and all, and that part has the hand's cream colours; when that picture has something drawn
over the hand (`drawn_over`: decided from the picture itself, not from the recordings checked), the whole picture must also
appear exactly in the form's first sighting's frame, so a different picture drawn over it is new), or `new`; it counts how
many times each picture was found, and exits 1 when a form is new.
"""

from __future__ import annotations

import argparse
import hashlib
import random
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

from leafpeek import own_tree
from leafpeek.builtin import pointer, slots
from leafpeek.engine.analysis import _scale
from leafpeek.frames import data, pictures

FOLDER = Path(__file__).parent.parent / "leafpeek/builtin/templates/pointer-hand"
SMALLEST, LARGEST, WIDEST, CREAM_PIXELS = 60, 700, 30, 30  # a region that may be the hand (step 2)
PLACES = 3  # the fewest places a form is seen at
SHIFT, COVERED = 3, 10  # a form's inside within another's at this shift, with this many fewer pixels: the hand covered (step 3)
SAMPLE, SHARED = 300, 0.97  # sightings compared for a form's picture, and the share that must agree on a pixel (step 4)
AROUND = 16  # how far round a covered form's region what is drawn over it is looked for (step 4)
SIZE = 32
BACK = 24  # the rows from here down are the back of the hand, the same in every form
# Groups seen at 3 or more places that are not the hand, by `fingerprint` of their picture, in the Mac's recordings of
# 2026-12-03 to 2026-12-13 (all item pictures with white and cream in them, looked at enlarged): Pet Food's carton in two groups
# (one where a description's edge cuts it), a white top in two, and a white curled item.
NOT_THE_HAND = {
    "eb640b0fb6c5074d": "Pet Food's picture",
    "b5e3b003d32dfe6e": "Pet Food's picture, cut by something beside it",
    "27c475912144df5d": "an item's picture, a white top",
    "b15249785710b3d8": "an item's picture, a white top, cut by something beside it",
    "52d9f1b6bcaa97e3": "an item's picture, a white curled item",
}
CREAM = slots.HAND_CREAMS


def _key(pixels: np.ndarray) -> np.ndarray:
    return (pixels[..., 0].astype(np.int32) << 16) | (pixels[..., 1].astype(np.int32) << 8) | pixels[..., 2]


def frame_as_read(pixels: np.ndarray, any_height: bool) -> np.ndarray | None:
    """The frame at the interface's own size, or None when its colours may be smoothed (step 1)."""
    if _scale(pixels) == 2:
        return np.ascontiguousarray(pixels[::2, ::2])
    return pixels if any_height or pixels.shape[0] == 768 else None


def regions(pixels: np.ndarray) -> list[tuple[int, int, bytes]]:
    """Every region that may be the hand (step 2): its top and left (of its picture, the ring included) and its picture as bytes."""
    key = _key(pixels)
    cream = np.isin(key, _key(CREAM[None])[0])
    if int(cream.sum()) < CREAM_PIXELS:
        return []
    count, labels, stats, _ = cv2.connectedComponentsWithStats((key != 0).astype(np.uint8), connectivity=4)
    height, width = key.shape
    found = []
    for i in np.unique(labels[cream]):
        x, y, w, h, area = (int(v) for v in stats[i])
        if not (SMALLEST <= area <= LARGEST and w <= WIDEST and h <= WIDEST):
            continue
        if x < 2 or y < 2 or x + w > width - 2 or y + h > height - 2:
            continue
        inside = labels[y:y + h, x:x + w] == i
        colours = key[y:y + h, x:x + w][inside]
        if int(np.isin(colours, _key(CREAM[None])[0]).sum()) < CREAM_PIXELS or not (colours == 0xFFFFFF).any():
            continue
        region = np.zeros((h + 2, w + 2), np.uint8)
        region[1:-1, 1:-1] = inside
        ring = cv2.dilate(region, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)).astype(bool) & ~region.astype(bool)
        cut = pixels[y - 1:y + h + 1, x - 1:x + w + 1].copy()
        cut[~(region.astype(bool) | ring)] = 0
        found.append((y - 1, x - 1, bytes([h + 2, w + 2]) + region.tobytes() + ring.tobytes() + cut.tobytes()))
    return found


def unpacked(picture: bytes) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A group's picture: the region (true where the hand's inside is), its black ring, and the colours."""
    h, w = picture[0], picture[1]
    n = h * w
    region = np.frombuffer(picture[2:2 + n], bool).reshape(h, w)
    ring = np.frombuffer(picture[2 + n:2 + 2 * n], bool).reshape(h, w)
    return region, ring, np.frombuffer(picture[2 + 2 * n:], np.uint8).reshape(h, w, 3)


def fingerprint(picture: bytes) -> str:
    return hashlib.sha256(picture).hexdigest()[:16]


def _frames(recording: str):
    folder = data.recording_path(recording) / "frames"
    return [(recording, path.name) for path in sorted(folder.glob("*.png"))]


def _search(job: tuple[str, str, bool]) -> list[tuple[str, str, int, int, bytes]]:
    recording, name, any_height = job
    pixels = pictures.read(data.recording_path(recording) / "frames" / name)
    if pixels is None:
        return []
    pixels = frame_as_read(pixels, any_height)
    return [] if pixels is None else [(recording, name, top, left, picture) for top, left, picture in regions(pixels)]


def search(recordings: list[str], any_height: bool, jobs: int) -> dict[bytes, list[tuple[str, str, int, int]]]:
    """Every sighting of every region, grouped by its exact picture (step 3)."""
    work = [(recording, name, any_height) for one in recordings for recording, name in _frames(one)]
    groups: dict[bytes, list[tuple[str, str, int, int]]] = defaultdict(list)
    with Pool(jobs) as pool:
        for found in pool.imap(_search, work, chunksize=16):
            for recording, name, top, left, picture in found:
                groups[picture].append((recording, name, top, left))
    print(f"{len(work)} frames, {sum(map(len, groups.values()))} regions in {len(groups)} groups", flush=True)
    return groups


def _inside_within(small: bytes, large: bytes) -> bool:
    """Whether `small`'s inside lies, colours and all, within `large`'s, its top left at most SHIFT pixels beyond `large`'s
    bounds (step 3)."""
    region, _, colours = unpacked(small)
    big_region, _, big_colours = unpacked(large)
    ys, xs = np.nonzero(region)
    for dy in range(-SHIFT, big_region.shape[0] - region.shape[0] + SHIFT + 1):
        for dx in range(-SHIFT, big_region.shape[1] - region.shape[1] + SHIFT + 1):
            y, x = ys + dy, xs + dx
            if y.min() < 0 or x.min() < 0 or y.max() >= big_region.shape[0] or x.max() >= big_region.shape[1]:
                continue
            if big_region[y, x].all() and (big_colours[y, x] == colours[ys, xs]).all():
                return True
    return False


def sorted_out(groups: dict[bytes, list]) -> tuple[list[bytes], list[tuple[bytes, str]], dict[bytes, str]]:
    """The forms, most seen first; the other groups seen at PLACES or more places with the reason each was left out; and, for
    each form that is the hand with something drawn over it, what it says of that."""
    seen = sorted((p for p, s in groups.items() if len({(r, t, l) for r, _, t, l in s}) >= PLACES), key=lambda p: -len(groups[p]))
    known = [(p, "not the hand (known): " + NOT_THE_HAND[fingerprint(p)]) for p in seen if fingerprint(p) in NOT_THE_HAND]
    candidates = [p for p in seen if fingerprint(p) not in NOT_THE_HAND]
    covered = {}
    size = {p: int(unpacked(p)[0].sum()) for p in candidates}
    for p in candidates:
        larger = next((q for q in candidates if q is not p and size[q] - size[p] >= COVERED and _inside_within(p, q)), None)
        if larger is not None:
            covered[p] = (f"the hand with something drawn over it, cut with it: its inside ({size[p]} pixels) lies within group "
                          f"{fingerprint(larger)}'s ({size[larger]})")
    return candidates, known, covered


def _frame(recording: str, name: str) -> np.ndarray:
    pixels = pictures.read(data.recording_path(recording) / "frames" / name)
    return frame_as_read(pixels, True)


def _crop(recording: str, name: str, top: int, left: int, height: int, width: int) -> np.ndarray:
    """A part of a frame as read, black where it lies beyond the frame."""
    pixels = _frame(recording, name)
    out = np.zeros((height, width, 3), np.uint8)
    y0, x0 = max(top, 0), max(left, 0)
    part = pixels[y0:top + height, x0:left + width]
    out[y0 - top:y0 - top + part.shape[0], x0 - left:x0 - left + part.shape[1]] = part
    return out


def picture_of(picture: bytes, sightings: list[tuple[str, str, int, int]], covered: bool = False) -> np.ndarray:
    """The form's picture, blue, green, red and see-through, cropped to its solid pixels (step 4); for the hand with something
    drawn over it, with what is drawn over it."""
    region, _, _ = unpacked(picture)
    h, w = region.shape
    margin = AROUND if covered else 2
    chosen = random.Random(0).sample(sightings, min(SAMPLE, len(sightings)))
    crops = np.stack([_crop(r, n, t - margin, l - margin, h + 2 * margin, w + 2 * margin) for r, n, t, l in chosen])
    inner = np.pad(region, margin)
    shared = np.zeros(inner.shape, bool)
    colours = np.zeros((*inner.shape, 3), np.uint8)
    near = cv2.dilate(inner.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    for y, x in zip(*np.nonzero(np.ones(inner.shape, bool) if covered else near)):
        colour, times = Counter(map(tuple, crops[:, y, x].tolist())).most_common(1)[0]
        shared[y, x], colours[y, x] = times >= SHARED * len(crops), colour
    black = (colours == 0).all(-1)
    if covered:  # what agrees and joins the region side by side: the hand, and what is drawn over it with its outline
        _, labels = cv2.connectedComponents(shared.astype(np.uint8), connectivity=4)
        joined = np.isin(labels, np.unique(labels[inner])) & shared
        drawn = joined & ~black
        keep = drawn | (joined & black & cv2.dilate(drawn.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool))
    else:
        keep = shared & near & (inner | black)
    out = np.zeros((*inner.shape, 4), np.uint8)
    out[keep] = np.concatenate([colours[keep], np.full((int(keep.sum()), 1), 255, np.uint8)], axis=1)
    ys, xs = np.nonzero(keep)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def placed(cropped: np.ndarray, reference: np.ndarray | None) -> tuple[np.ndarray, tuple[int, int]]:
    """In 32 by 32, with its back of the hand where `reference`'s is (most pixels of rows BACK and below the same), or, with no
    reference, its lowest row at row 30 and its rightmost column at column 27 (as the pointing hand's); and the crop's place."""
    h, w = cropped.shape[:2]
    if h > SIZE or w > SIZE:
        sys.exit(f"a form is {h} by {w} pixels, larger than {SIZE} by {SIZE}: the search's pictures cannot hold it; look at it "
                 "and decide what it is")
    if reference is None:
        top, left = 30 - (h - 1), 27 - (w - 1)
    else:
        best = None
        for top in range(0, SIZE - h + 1):
            for left in range(0, SIZE - w + 1):
                canvas = np.zeros((SIZE, SIZE, 4), np.uint8)
                canvas[top:top + h, left:left + w] = cropped
                both = (canvas[BACK:, :, 3] > 0) & (reference[BACK:, :, 3] > 0)
                same = int((both & (canvas[BACK:, :, :3] == reference[BACK:, :, :3]).all(-1)).sum())
                if best is None or same > best[0]:
                    best = (same, top, left)
        _, top, left = best
    canvas = np.zeros((SIZE, SIZE, 4), np.uint8)
    canvas[top:top + h, left:left + w] = cropped
    return canvas, (top, left)


def which(picture: bytes, folder: Path) -> str | None:
    """The picture in the folder that this group is exactly: at some place, the group's inside is the largest part of that
    picture's non-black solid pixels joined side by side (all of them, for a hand with nothing drawn over it), colours and all,
    and its ring is black there."""
    region, ring, colours = unpacked(picture)
    h, w = region.shape
    for path in sorted(folder.glob("*.png")):
        form = pictures.read(path, cv2.IMREAD_UNCHANGED)
        solid = form[..., 3] > 0
        count, labels, stats, _ = cv2.connectedComponentsWithStats((solid & (form[..., :3] != 0).any(-1)).astype(np.uint8), connectivity=4)
        if count < 2:
            continue
        inner = labels == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        if int(inner.sum()) != int(region.sum()) or not np.isin(_key(form[..., :3][inner]), _key(CREAM[None])[0]).any():
            continue  # (the largest part must be the hand's: it has the hand's cream colours)
        for top in range(-1, SIZE - h + 2):
            for left in range(-1, SIZE - w + 2):
                window = np.zeros((h, w), bool)
                y0, x0 = max(top, 0), max(left, 0)
                y1, x1 = min(top + h, SIZE), min(left + w, SIZE)
                window[y0 - top:y1 - top, x0 - left:x1 - left] = inner[y0:y1, x0:x1]
                if not np.array_equal(window, region):
                    continue
                part = np.zeros((h, w, 4), np.uint8)
                part[y0 - top:y1 - top, x0 - left:x1 - left] = form[y0:y1, x0:x1]
                if (part[region][:, :3] == colours[region]).all() and ((part[ring][:, 3] > 0) & (part[ring][:, :3] == 0).all(-1)).all():
                    return path.stem
    return None


def drawn_over(form: np.ndarray) -> bool:
    """Whether a picture of the hand (blue, green, red and see-through) has something drawn over it: a solid pixel of a colour
    that is not one of the hand's own (`pointer.HAND_COLOURS`), black or white."""
    colours = {tuple(c) for c in form[..., :3][form[..., 3] > 0].tolist()}
    return bool(colours - pointer.HAND_COLOURS - {(0, 0, 0), (255, 255, 255)})


def place_of(canvas: np.ndarray, sighting: tuple[str, str, int, int]) -> tuple[int, int] | None:
    """Where the 32 by 32 picture appears exactly, every solid pixel, within 32 pixels of a sighting's top left, or None."""
    recording, frame, t, l = sighting
    shown, solid = _frame(recording, frame), canvas[..., 3] > 0
    return next(((t + dy, l + dx) for dy in range(-SIZE, SIZE) for dx in range(-SIZE, SIZE)
                 if 0 <= t + dy and 0 <= l + dx and t + dy + SIZE <= shown.shape[0] and l + dx + SIZE <= shown.shape[1]
                 and (shown[t + dy:t + dy + SIZE, l + dx:l + dx + SIZE][solid] == canvas[..., :3][solid]).all()), None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("recordings", nargs="*")
    parser.add_argument("--out", type=Path, default=FOLDER)
    parser.add_argument("--names", default="")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--any-height", action="store_true")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args(argv)
    own_tree.refuse_script(__file__, sys.argv[1:] if argv is None else argv)
    recordings = args.recordings or sorted(p.name for p in data.recordings_folder().iterdir() if (p / "frames").is_dir())
    groups = search(recordings, args.any_height, args.jobs)
    forms, left_out, covered = sorted_out(groups)

    def numbers(picture: bytes) -> str:
        sightings = groups[picture]
        return (f"{len(sightings)} sightings, {len({(r, t, l) for r, _, t, l in sightings})} places, "
                f"{len({r for r, *_ in sightings})} recordings")

    for picture, why in left_out:
        print(f"left out {fingerprint(picture)}: {numbers(picture)}; {why}")
    if args.check:
        found, new = Counter(), 0
        for picture in forms:
            name = which(picture, args.out)
            named = pictures.read(args.out / f"{name}.png", cv2.IMREAD_UNCHANGED) if name else None
            # Decided by the named picture, not by `covered`: that depends on the recordings checked also showing the hand
            # uncovered at PLACES or more places.
            if named is not None and drawn_over(named) and place_of(named, groups[picture][0]) is None:
                name = None  # the hand's part is that picture's, but what is drawn over it differs: a new form
            found[name or "new"] += len(groups[picture])
            new += name is None
            print(f"{fingerprint(picture)}: {name or 'new'}; {numbers(picture)}" + (f"; {covered[picture]}" if picture in covered else ""))
        for path in sorted(args.out.glob("*.png")):
            print(f"{path.stem}: found {found[path.stem]} times")
        return 1 if new else 0
    names = [n for n in args.names.split(",") if n]
    reference = None
    for n, picture in enumerate(forms):
        sightings = groups[picture]
        cropped = picture_of(picture, sightings, picture in covered)
        canvas, (top, left) = placed(cropped, reference)
        reference = canvas if reference is None else reference
        name = which(picture, args.out) if args.out.exists() else None
        name = name or (names[n] if n < len(names) else f"form-{n}")
        solid = canvas[..., 3] > 0
        recording, frame, *_ = sightings[0]
        place = place_of(canvas, sightings[0])  # where the 32 by 32 picture appears exactly, near the first sighting
        args.out.mkdir(parents=True, exist_ok=True)
        pictures.write(args.out / f"{name}.png", canvas)
        print(f"kept {name}.png ({fingerprint(picture)}): {numbers(picture)}, {int(solid.sum())} solid pixels; "
              f"appears exactly in {recording} frame {frame} at top left {place}" + (f"; {covered[picture]}" if picture in covered else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
