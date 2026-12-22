"""How long pictures sent as differences take at the most common large size, 2560 x 1440 with a doubled interface (work item
2026-12-20-server-part-6a-sending-less-the-python, criterion 18). Each limit is for the fastest of several tries, so that a busy computer
does not fail it by chance. The limit for a plain message is in test_host_process_less.py."""

from __future__ import annotations

import time
import zlib

import numpy as np
import pytest

from leafpeek.engine.analysis import analyse
from leafpeek.engine.asking import check_strip
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames.parts import Head, Held, Refused
from parts_pictures import SIZE, WITH_A_PLAYER_SHOP, scene
from parts_sender import SIGNATURE, Reads, Sender, chunk, halve, header, message, png_of, strip_of

pytestmark = pytest.mark.timing

FULL = (2 * SIZE[0], 2 * SIZE[1])
TAKEN = 0.06  # seconds for one message, of the half a second there is until the next
CHECKED = 0.02  # for a check alone, before or after that


def fastest(act, tries=5):
    took = []
    for _ in range(tries):
        began = time.perf_counter()
        act()
        took.append(time.perf_counter() - began)
    return min(took)


def doubled(pixels):
    return pixels.repeat(2, 0).repeat(2, 1)


def holding():
    held = Held()
    held.full(np.zeros((FULL[1], FULL[0], 3), np.uint8))
    return held


def take(held, content, places=None):
    head, png, _ = Head.read(content)
    return held.take(head, png, places, 2)


def test_the_dearest_picture_is_taken_in_time():
    """Noise in four channels is the most a real sender's picture can hold: nothing in it can be packed smaller."""
    noise = np.random.default_rng(1).integers(0, 256, (SIZE[1], SIZE[0], 3), np.uint8)
    held, sender = holding(), Sender(start=(0, 0), alpha=True)
    whole = sender.first(noise)
    assert fastest(lambda: take(held, whole)) < TAKEN
    places = {str(n): (0, 0, *SIZE) for n in range(16)}  # as many as are asked for, each as large as the picture
    parts = [sender.next(np.roll(noise, n, 1), places) for n in range(1, 6)]
    assert fastest(lambda: take(held, parts.pop(0), places)) < TAKEN


def test_a_part_costs_less_than_a_full_picture():
    """Taking and reading one, against the same for the full-size picture of the same moment, over a world as full of detail as the game's."""
    shown = scene(WITH_A_PLAYER_SHOP)
    world = (shown == 90).all(-1)
    shown[world] = np.random.default_rng(1).integers(60, 124, (world.sum(), 3), np.uint8)
    full, reads = doubled(shown), Reads()
    for way in ("P", "whole"):
        reads.show(full, way)
    raw, places, held = png_of(full), reads.named(), reads.held
    parts = [reads.sender.next(halve(full, (0, 0), True), places) for _ in range(5)]

    def part():
        pixels, made = take(held, parts.pop(0), places)
        analyse(pixels, BUILT_IN_EXTENSIONS, parts=made)

    def whole():
        analyse(reads.frames.submit(raw), BUILT_IN_EXTENSIONS)

    assert fastest(part) < fastest(whole)


def test_the_check_strip_is_compared_in_time():
    full = doubled(scene(WITH_A_PLAYER_SHOP))
    held, strip = halve(full, (0, 0), True), strip_of(full)
    assert fastest(lambda: check_strip(strip, held, (0, 0), True, FULL)) < CHECKED


@pytest.mark.parametrize("name", ["too many chunks", "hidden pixels"])
def test_a_picture_made_to_take_long_is_refused_in_time(name):
    row = SIZE[0] * 3 + 1
    if name == "too many chunks":
        chunks = chunk(b"IDAT", b"") * 200_000
    else:
        chunks = chunk(b"IDAT", zlib.compress(bytes(row * SIZE[1] + 100_000_000), 9))
    content = message(Sender(start=(0, 0)).head(None), SIGNATURE + header(*SIZE) + chunks + chunk(b"IEND", b""))

    def refused():
        with pytest.raises(Refused):
            take(holding(), content)

    assert fastest(refused) < CHECKED
