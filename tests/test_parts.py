"""Pictures sent as differences: what is refused, what is held, and what the engine gets (`leafpeek.frames.parts`; work item
2026-12-20-server-part-6a-sending-less-the-python, criteria 1, 2, 10 and 12)."""

from __future__ import annotations

import json
import threading
import zlib

import cv2
import numpy as np
import pytest

from leafpeek.engine.analysis import _every_other, _halved, _scale
from leafpeek.frames import parts
from leafpeek.frames.parts import Head, Held, Parts, Refused, checksum, numbered, pixels_of
from parts_pictures import only, rebuilt
from parts_sender import SIGNATURE, Sender, chunk, halve, header, message, png_of

FULL = (124, 90)  # the width and height of the full-size pictures here
SMALL = (62, 45)
PLACES = {"one": (2, 3, 20, 10), "two": (40, 30, 22, 15)}
OVERLAPPING = {"one": (2, 3, 30, 20), "two": (20, 10, 30, 30)}


def noise(seed, size=SMALL):
    return np.random.default_rng(seed).integers(0, 256, (size[1], size[0], 3), np.uint8)


def give(held, content, places=None, scale=2):
    """One `H` as the host process will handle it: a head that is refused leaves nothing held either."""
    try:
        head, png, _ = Head.read(content)
    except Refused:
        held.empty()
        raise
    return held.take(head, png, places, scale)


def opened(sender=None, seed=1, size=FULL):
    """What is held after a `P` and, for a doubled interface, a first whole; with the sender that sent it."""
    held = Held()
    held.full(noise(99, size))
    sender = sender or Sender(start=(0, 0))
    if sender.start is None:
        sender.held = noise(99, size)
    else:
        give(held, sender.first(noise(seed)))
    return held, sender


def nothing_is_held(held, sender):
    """Every `H` but a first whole is refused, and then a first whole is taken."""
    content = sender.next(noise(50))
    with pytest.raises(Refused):
        give(held, content)
    assert give(held, sender.first(noise(51)))[1] == Parts(sender.start, sender.exact, None)


# --- By the checksum alone

def test_a_message_sent_twice_that_changes_a_pixel_is_refused():
    held, sender = opened()
    content = sender.next(noise(2))
    give(held, content)
    with pytest.raises(Refused, match="builds on"):
        give(held, content)
    nothing_is_held(held, sender)


def test_a_message_after_one_that_was_lost_is_refused():
    held, sender = opened()
    sender.next(noise(2))
    with pytest.raises(Refused, match="builds on"):
        give(held, sender.next(noise(3)))
    nothing_is_held(held, sender)


def test_a_message_that_builds_on_a_first_whole_that_was_lost_is_refused():
    """Two first wholes of the same size, start and `exact`: only the first came through."""
    held, sender = opened()
    sender.first(noise(2))
    with pytest.raises(Refused, match="builds on"):
        give(held, sender.next(noise(3)))
    nothing_is_held(held, sender)


def test_a_message_that_builds_on_a_full_picture_that_was_lost_is_refused():
    """The same with two `P`s of one size, at normal size."""
    held = Held()
    held.full(noise(1, FULL))
    sender = Sender(noise(2, FULL))
    with pytest.raises(Refused, match="builds on"):
        give(held, sender.next(noise(3, FULL)), scale=1)


def test_a_message_that_changed_nothing_can_be_lost_or_repeated():
    held, sender = opened()
    content = sender.next(sender.held)
    give(held, content)
    give(held, content)
    give(held, sender.next(noise(2)))


def test_the_checksum_is_that_of_the_blue_green_red_bytes_row_by_row():
    pixels = np.arange(2 * 3 * 3, dtype=np.uint8).reshape(2, 3, 3)
    assert checksum(pixels) == zlib.crc32(bytes(range(18)))
    assert checksum(pixels[:, ::-1]) == zlib.crc32(pixels[:, ::-1].tobytes())  # also when its rows do not lie one after another


# --- The head

GOOD = {"picture": 1, "on": None, "start": [0, 0], "exact": False, "places": None, "strip": 0}


def without(key):
    return {name: value for name, value in GOOD.items() if name != key}


HEADS = {
    "no content": b"", "three bytes": b"\0\0\0", "a length beyond the content": b"\0\0\0\x50{}", "a length of 4 GB": b"\xff" * 4 + b"{}",
    "1,001 bytes": message(json.dumps(GOOD).encode().ljust(1001), png_of(noise(2))),
    "not JSON": message(b"{on: 1}", b""), "not text": message(b"\xff\xfe\xfd\x80", b""), "NaN": message(b'{"on": NaN}', b""),
    "nested": message(b"[" * 1000, b""), "objects nested": message(b'{"a":' * 200, b""), "a number of 990 digits": message(b"9" * 990, b""),
    "a list": message(b"[]", b""), "a number": message(b"5", b""), "null": message(b"null", b""),
    **{f"no {key}": message(without(key), b"") for key in GOOD}, "a key too many": message(GOOD | {"more": 1}, b""),
    **{f"picture is {value}": message(GOOD | {"picture": value}, b"") for value in (True, 5.0, -1, 2 ** 53, None, "5", [5])},
    **{f"on is {value}": message(GOOD | {"on": value}, b"") for value in (True, 5.0, -1, 2 ** 32, "5", [5])},
    **{f"places is {value}": message(GOOD | {"places": value}, b"") for value in (True, 5.0, -1, 0, "5", [5])},
    **{f"strip is {value}": message(GOOD | {"strip": value}, b"") for value in (True, 5.0, -1, None, "5")},
    **{f"exact is {value}": message(GOOD | {"exact": value}, b"") for value in (0, 1, None, "true")},
    **{f"start is {value}": message(GOOD | {"start": value}, b"")
       for value in ([2, 0], [0, -1], [True, 0], [0.0, 0], [0], [0, 0, 0], [], 0, "00", {"0": 0}, [[0], 0], [None, None])},
    "a strip longer than the content": message(GOOD | {"strip": 100_000}, png_of(noise(2))),
    "a strip in a part": message(GOOD | {"on": 5, "places": 1, "strip": 4}, png_of(noise(2)), b"1234"),
    "a strip at normal size": message(GOOD | {"on": 5, "start": None, "strip": 4}, png_of(noise(2)), b"1234"),
    "places in a first whole": message(GOOD | {"places": 1}, png_of(noise(2))),
    "exact and a row down": message(GOOD | {"start": [1, 0], "exact": True}, png_of(noise(2))),
    "exact at normal size": message(GOOD | {"start": None, "exact": True}, png_of(noise(2))),
}


@pytest.mark.parametrize("content", HEADS.values(), ids=HEADS)
def test_a_wrong_head_is_refused(content):
    with pytest.raises(Refused):
        Head.read(content)
    held, sender = opened()
    with pytest.raises(Refused):
        give(held, content)
    nothing_is_held(held, sender)


def test_a_right_head_is_read_and_its_strip_cut_off():
    png = png_of(noise(2))
    assert Head.read(message(GOOD, png)) == (Head(1, None, (0, 0), False, None, 0), png, b"")
    assert Head.read(message(GOOD | {"picture": 2 ** 53 - 1, "on": 2 ** 32 - 1, "start": [1, 1], "strip": 4}, png, b"1234")) == (Head(2 ** 53 - 1, 2 ** 32 - 1, (1, 1), False, None, 4), png, b"1234")
    assert Head.read(message(json.dumps(GOOD).encode().ljust(1000), png))[0].start == (0, 0)


@pytest.mark.parametrize("content", [b"", b"\0\0\0", png_of(noise(2)), message({}, b""), message({"picture": 1, "on": None}, b""), message(b"[1]", b""),
                                     message(b'{"picture": 1}'.ljust(1001), b""), *(message({"picture": n}, b"") for n in (True, 5.0, -1, 2 ** 53, None, "1"))])
def test_a_wrong_head_of_a_full_size_picture_is_refused(content):
    with pytest.raises(Refused, match="head|picture"):
        numbered(content)


def test_the_number_of_a_full_size_picture_is_read_and_its_head_cut_off():
    for number in (0, 2 ** 53 - 1):
        assert numbered(message({"picture": number}, b"rest")) == (number, b"rest")


def test_a_nested_head_is_refused_on_a_thread_with_a_small_stack():
    """The host process reads messages on a thread of its own, whose stack is 512 KB on a Mac."""
    refused = []

    def read():
        for content in (HEADS["nested"], HEADS["objects nested"]):
            with pytest.raises(Refused):
                Head.read(content)
            refused.append(content)

    before = threading.stack_size(512 * 1024)
    try:
        thread = threading.Thread(target=read)
        thread.start()
    finally:
        threading.stack_size(before)
    assert thread.join(10) is None and not thread.is_alive()
    assert len(refused) == 2


# --- What a message says against what is held

def test_before_any_full_picture_everything_is_refused():
    for places in (None, PLACES):
        with pytest.raises(Refused, match="full-size"):
            give(Held(), Sender(start=(0, 0)).first(noise(1)), places)


def test_without_a_known_size_of_the_interface_everything_is_refused():
    held, sender = opened()
    with pytest.raises(Refused, match="full-size"):
        give(held, sender.first(noise(2)), scale=None)


@pytest.mark.parametrize("start, scale", [(None, 2), ((0, 0), 1)])
def test_a_start_that_does_not_fit_the_interface_s_size_is_refused(start, scale):
    held = Held()
    held.full(noise(1, FULL))
    with pytest.raises(Refused, match="start"):
        give(held, Sender(start=start).first(noise(2, SMALL if start else FULL)), scale=scale)


@pytest.mark.parametrize("changed", [{"start": (1, 0)}, {"start": (0, 1)}, {"exact": True}])
def test_another_start_or_exact_needs_a_first_whole(changed):
    held, sender = opened()
    for name, value in changed.items():
        setattr(sender, name, value)
    with pytest.raises(Refused, match="start"):
        give(held, sender.next(noise(2)))
    size = (SMALL[0] - sender.start[1], SMALL[1] - sender.start[0])
    assert give(held, sender.first(noise(3, size)))[1].start == sender.start


def test_a_full_picture_of_a_doubled_interface_needs_a_first_whole():
    """A held `P` has no start, so nothing halved can build on it."""
    held = Held()
    held.full(noise(1, FULL))
    sender = Sender(noise(1, FULL), start=(0, 0))
    head = sender.head(checksum(noise(1, FULL)))
    with pytest.raises(Refused, match="start"):
        give(held, message(head, png_of(noise(2))))


def test_places_that_are_not_known_are_refused_and_so_are_places_nobody_asked_for():
    held, sender = opened()
    with pytest.raises(Refused, match="places"):
        give(held, sender.next(noise(2), PLACES), None)
    held, sender = opened()
    with pytest.raises(Refused, match="places"):
        give(held, sender.next(noise(2)), PLACES)


def test_a_full_picture_that_was_refused_leaves_nothing_held():
    held = Held()
    held.full(noise(1, FULL))
    held.empty()
    with pytest.raises(Refused, match="builds on"):
        give(held, Sender(noise(1, FULL)).next(noise(2, FULL)), scale=1)


# --- The PNG (criterion 2)

RAW = b"".join(b"\0" + row.tobytes() for row in noise(3)[:, :, ::-1])  # each row's filter, then red, green, blue
STREAM = zlib.compress(RAW)
IEND = chunk(b"IEND", b"")


def made(stream=STREAM, start=None, extra=b"", after=b"", pieces=1, wrong=0):
    step = max(1, -(-len(stream) // pieces))
    data = b"".join(chunk(b"IDAT", stream[at:at + step], wrong) for at in range(0, len(stream), step))
    return SIGNATURE + (header(*SMALL) if start is None else start) + extra + data + IEND + after


def with_filter(row, byte):
    at = row * (1 + 3 * SMALL[0])
    return RAW[:at] + bytes([byte]) + RAW[at + 1:]


LONGEST = len(RAW) - SMALL[1] + 64 * 1024  # raw pixels and 64 KB
BEFORE_THE_DECODER = {
    "nothing": b"", "another signature": b"GIF89a" + made()[6:], "the signature alone": SIGNATURE,
    "another width": made(start=header(SMALL[0] + 1, SMALL[1])), "another height": made(start=header(SMALL[0], SMALL[1] - 1)),
    "a huge size": made(start=header(2 ** 31 - 1, 2 ** 31 - 1)), "16 bits": made(start=header(*SMALL, depth=16)), "4 bits": made(start=header(*SMALL, depth=4)),
    "a palette": made(start=header(*SMALL, colour=3)), "grey": made(start=header(*SMALL, colour=0)), "interlaced": made(start=header(*SMALL, interlaced=1)),
    "no header": SIGNATURE + chunk(b"IDAT", STREAM) + IEND, "a short header": made(start=chunk(b"IHDR", b"\0" * 12)),
    "another way to compress": made(start=chunk(b"IHDR", bytes([0, 0, 0, SMALL[0], 0, 0, 0, SMALL[1], 8, 2, 1, 0, 0]))),
    "too many bytes": made(extra=chunk(b"tEXt", b"a" * (LONGEST - len(made()) - 11))),
    "a text of 7 MB": made(extra=chunk(b"tEXt", b"a" * 7_000_000)),
    "bytes after its end": made(after=b"\0"), "a chunk after its end": made(after=chunk(b"tEXt", b"")), "no end": made()[:-12], "a cut end": made()[:-1],
    "an end with content": made()[:-12] + chunk(b"IEND", b"x"), "a chunk longer than the rest": made()[:-12] + b"\0\0\0\x05IEND\0\0\0\0",
    "a chunk of 4 GB": made()[:-12] + b"\xff\xff\xff\xffIDAT\0\0\0\0", "no pixel data": SIGNATURE + header(*SMALL) + IEND,
    "a byte short": made(zlib.compress(RAW[:-1])), "a byte long": made(zlib.compress(RAW + b"\0")), "empty data": made(zlib.compress(b"")),
    "a stream without an end": made(STREAM[:-4]), "a stream cut in the middle": made(STREAM[:500]), "bytes after the stream": made(STREAM + b"x"),
    "a second stream": made(STREAM + STREAM), "a wrong checksum of the stream": made(STREAM[:-1] + bytes([STREAM[-1] ^ 1])), "not a stream": made(b"no" * 50),
    "bytes after the stream in a chunk of their own": made()[:-12] + chunk(b"IDAT", b"x") + IEND,
    "a wrong checksum of the header": made(start=header(*SMALL)[:-1] + bytes([header(*SMALL)[-1] ^ 1])),
    "a wrong checksum of the pixel data": made(wrong=1), "a wrong checksum of the last piece": made(pieces=3)[:-13] + b"x" + IEND,
    "a wrong checksum of the end": made()[:-1] + b"x",
    **{f"the filter byte {byte} in row {row}": made(zlib.compress(with_filter(row, byte)), pieces=pieces)
       for row, byte, pieces in ((0, 5, 1), (0, 255, 7), (SMALL[1] - 1, 5, 1), (20, 9, 500))},
}


@pytest.fixture
def decoded(monkeypatch):
    """What the decoder was given."""
    given, decode = [], cv2.imdecode
    monkeypatch.setattr(parts.cv2, "imdecode", lambda data, how: given.append(bytes(data)) or decode(data, how))
    return given


@pytest.mark.parametrize("png", BEFORE_THE_DECODER.values(), ids=BEFORE_THE_DECODER)
def test_a_wrong_png_is_refused_before_it_is_decoded(png, decoded):
    with pytest.raises(Refused):
        pixels_of(png, *SMALL)
    assert not decoded
    held, sender = opened()
    with pytest.raises(Refused):
        give(held, message(GOOD, png))
    nothing_is_held(held, sender)


@pytest.mark.parametrize("size", [(1_000_001, 1), (1, 1_000_001)])
def test_a_side_longer_than_the_decoder_takes_is_refused_before_it(size, decoded):
    """libpng's own limit. It writes a line in the program's log for each such picture."""
    with pytest.raises(Refused):
        pixels_of(made(zlib.compress(b"\0" * size[1] * (1 + 3 * size[0])), header(*size)), *size)
    assert not decoded


def test_every_filter_a_row_can_have_is_taken():
    for byte in range(5):
        assert pixels_of(made(zlib.compress(with_filter(20, byte))), *SMALL).shape == (SMALL[1], SMALL[0], 3)


@pytest.mark.parametrize("seed", range(8))
def test_a_damaged_png_writes_nothing_in_the_program_s_log(seed, capfd):
    """libpng writes a line for each PNG it finds wrong, and a stranger could fill the log with them. Bytes are changed anywhere, and
    half the time the checksums are put right again."""
    rng = np.random.default_rng(seed)
    for _ in range(50):
        stream = bytearray(zlib.compress(RAW, int(rng.integers(0, 10))) if rng.random() < 0.5 else zlib.compress(with_filter(*map(int, rng.integers(0, (45, 256))))))
        if rng.random() < 0.5:
            stream[int(rng.integers(len(stream)))] ^= int(rng.integers(1, 256))
        png = bytearray(made(bytes(stream), pieces=int(rng.integers(1, 5))))
        if rng.random() < 0.5:
            png[int(rng.integers(len(png)))] ^= int(rng.integers(1, 256))
        try:
            pixels_of(bytes(png), *SMALL)
        except Refused:
            pass
    assert capfd.readouterr() == ("", "")


def test_an_error_of_the_decoder_is_a_refusal(monkeypatch):
    def failing(data, how):
        raise cv2.error("too wide")

    monkeypatch.setattr(parts.cv2, "imdecode", failing)
    with pytest.raises(Refused):
        pixels_of(made(), *SMALL)


@pytest.mark.parametrize("pieces", [1, 7, 500])
def test_a_right_png_is_decoded_from_its_three_kinds_of_chunk_alone(pieces, decoded):
    """The text and the colour profile stay out of the decoder: it would unpack them, and a turned picture's note would turn it."""
    extra = chunk(b"tEXt", b"a" * 50_000) + chunk(b"iCCP", b"p\0\0" + zlib.compress(b"\0" * 10_000)) + chunk(b"eXIf", b"MM\0*")
    assert np.array_equal(pixels_of(made(extra=extra, pieces=pieces), *SMALL), noise(3))
    assert decoded == [made(pieces=pieces)]


def test_a_png_with_four_channels_loses_only_the_opaque_one():
    assert np.array_equal(pixels_of(png_of(noise(3), alpha=True), *SMALL), noise(3))


def test_the_longest_png_and_the_most_chunks_are_taken_and_one_more_is_not():
    just = made(extra=chunk(b"tEXt", b"a" * (LONGEST - len(made()) - 12)))
    assert len(just) == LONGEST and np.array_equal(pixels_of(just, *SMALL), noise(3))
    size = (400, 400)  # room for 10,000 chunks
    stream = zlib.compress((b"\0" * (1 + 400 * 3)) * 400)
    for more, right in ((0, True), (1, False)):
        png = made(stream, header(*size), extra=chunk(b"tEXt", b"") * (parts.MOST_CHUNKS - 3 + more))
        if right:
            assert not pixels_of(png, *size).any()
        else:
            with pytest.raises(Refused, match="chunks"):
                pixels_of(png, *size)


@pytest.fixture
def unpacked(monkeypatch):
    """How many bytes each call unpacked."""
    counts, real = [], zlib.decompressobj

    class Counting:
        def __init__(self):
            self._real = real()

        def decompress(self, data, most):
            assert most > 0  # 0 would mean without a limit
            counts.append(len(found := self._real.decompress(data, most)))
            return found

        def __getattr__(self, name):
            return getattr(self._real, name)

    monkeypatch.setattr(parts.zlib, "decompressobj", Counting)
    return counts


def test_a_png_that_hides_much_is_unpacked_only_as_far_as_its_size_needs(unpacked):
    size = (400, 400)
    png = made(zlib.compress(b"\0" * 100_000_000, 9), header(*size), pieces=50)
    with pytest.raises(Refused):
        pixels_of(png, *size)
    assert sum(unpacked) == 400 * (1 + 400 * 3) + 1


def test_nothing_is_unpacked_after_the_stream_s_end(unpacked):
    """Python joins what follows a stream's end anew at each call: 9,900 chunks of 4,500 bytes there took it 22 seconds."""
    png = made()[:-12] + chunk(b"IDAT", b"x") * 100 + IEND
    with pytest.raises(Refused):
        pixels_of(png, *SMALL)
    assert unpacked == [len(RAW)]


# --- Holding and rebuilding

@pytest.mark.parametrize("size", [(124, 90), (125, 91), (127, 90)])
@pytest.mark.parametrize("start", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_a_halved_picture_is_made_full_size_and_halves_back_to_itself(size, start):
    small = halve(noise(5, size), start)
    held = Held()
    held.full(noise(99, size))
    full, made_of = give(held, Sender(start=start).first(small))
    assert full.shape == (size[1], size[0], 3) and made_of == Parts(start, False, None)
    assert np.array_equal(full, rebuilt(small, start, size))
    assert np.array_equal(_halved(full, *start), small)
    assert not full.flags.writeable


def test_the_kit_s_way_of_averaging_is_the_engine_s():
    full = noise(6, (256, 180))
    for start in ((0, 0), (1, 0), (0, 1), (1, 1)):
        assert np.array_equal(halve(full, start), _halved(full, *start))


@pytest.mark.parametrize("alpha", [False, True])
@pytest.mark.parametrize("start", [None, (0, 0), (1, 1)])
def test_differences_add_up_to_the_true_picture(start, alpha):
    """Pictures of noise, so that every value wraps round 0 and 255 somewhere. A part changes only its places."""
    size, scale = FULL if start is None else (SMALL[0] - start[1], SMALL[1] - start[0]), 1 if start is None else 2
    held, sender = Held(), Sender(start=start, alpha=alpha)
    held.full(noise(0, FULL))
    if start is None:
        sender.held = noise(0, FULL)
    else:
        give(held, sender.first(noise(0, size)))
    true = noise(0, size)
    for seed, places in enumerate([PLACES, None, OVERLAPPING, OVERLAPPING, PLACES, None], 1):
        picture = noise(seed, size)
        full, made_of = give(held, sender.next(picture, places), places, scale)
        true = picture if places is None else np.where(only(np.ones_like(true), places.values()) == 1, picture, true)
        assert np.array_equal(sender.held, true)
        assert np.array_equal(full, rebuilt(picture if places is None else only(picture, places.values()), start, FULL))
        assert made_of == Parts(start, False, places)
        assert np.array_equal(held.pixels, true)


def test_what_a_part_says_outside_its_places_is_not_looked_at():
    held, sender = opened()
    before = sender.held
    head = sender.head(checksum(before), places=1)
    full, _ = give(held, message(head, png_of(noise(7))), PLACES)
    assert np.array_equal(full, rebuilt(only(before + noise(7), PLACES.values()), (0, 0), FULL))
    outside = only(np.ones_like(before), PLACES.values()) == 0
    assert np.array_equal(held.pixels[outside], before[outside])


def test_what_is_held_and_given_cannot_be_changed_from_outside():
    held = Held()
    held.full(noise(1, FULL))
    full, _ = give(held, Sender(noise(1, FULL)).next(noise(2, FULL)), scale=1)
    assert not full.flags.writeable and not held.pixels.flags.writeable


def test_a_picture_too_small_to_halve_is_refused():
    for size in ((1, 40), (40, 1), (1, 1)):
        held = Held()
        held.full(noise(1, size))
        head = message(GOOD | {"start": [1, 1]}, made(zlib.compress(b""), header((size[0] - 1) // 2, (size[1] - 1) // 2)))
        with pytest.raises(Refused):
            give(held, head)


def test_a_rebuilt_picture_passes_the_test_for_a_double():
    """Why the engine is told the start and does not search for it: at (0, 0) every rebuilt picture looks like an exact double."""
    held = Held()
    held.full(np.zeros((1440, 2560, 3), np.uint8))
    full, _ = give(held, Sender(start=(0, 0)).first(noise(1, (1280, 720))))
    assert _scale(full) == 2


@pytest.mark.parametrize("down, across", [(0, 0), (1, 0), (0, 1), (1, 1)])
def test_every_other_pixel_is_what_numpy_s_steps_take(down, across):
    """OpenCV takes them where both sides are even. Also from a part of a larger picture, whose rows do not lie side by side in memory.

    `_every_other` rests on OpenCV's "nearest" taking the first pixel of each block, and this test guards that: a version of OpenCV that takes another one fails here.
    A browser has an OpenCV of its own, which tests/test_reader_in_browser.py asks the same (`first_pixels_right`)."""
    random = np.random.default_rng(1)
    for height, width in [(1, 1), (2, 2), (1440, 2560), (1441, 2560), (1440, 2561), *random.integers(1, 700, (60, 2)).tolist()]:
        larger = random.integers(0, 256, (height + 3, width + 5, 3), np.uint8)
        for pixels in (larger[down:down + height, across:across + width], larger[down:, across:]):
            taken = _every_other(pixels)
            assert np.array_equal(taken, pixels[::2, ::2]) and taken.flags.c_contiguous and not np.shares_memory(taken, larger)
