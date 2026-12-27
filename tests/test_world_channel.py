"""The reader of "Select a world/channel": the sign, the world's name, the box, the channels and the ring."""

from __future__ import annotations

import time

import cv2
import login_screens as screens
import numpy as np
import pytest
from chrome_like import chrome_like, windows_like
from test_before_play import RECORDINGS, doubled, framed, large, real

from leafpeek.builtin import before_play, world_channel
from leafpeek.builtin.world_channel import Seen
from leafpeek.frames import pictures

NEW, OLD, BLURRED = "login-channel-2026-12-25", "auto-new-level-digit-20261216-130102", "game-restart"
ALL = range(1, 41)
HAND = (46, 6)  # over the ring's right side, where it stood when the owner clicked


def read(pixels):
    """As the engine does: only what the search for the book gives."""
    assert before_play.grid_known(pixels)
    return world_channel.read(before_play.book_at(pixels))


@pytest.mark.parametrize("send", [lambda p: p, chrome_like, lambda p: chrome_like(framed(p)), lambda p: chrome_like(doubled(p)), windows_like],
                         ids=["exact", "browser", "title bar", "double size", "browser on Windows"])
@pytest.mark.parametrize("channels", [range(n, n + 8) for n in ALL[::8]], ids=lambda c: f"{c[0]} to {c[-1]}")
def test_each_channel_gives_its_own_number(channels, send):
    for channel in channels:
        assert read(send(screens.channels(ring=channel, hand=HAND))) == Seen("channels", True, "Windia", False, True, channel)


def test_without_a_ring_no_channel():
    assert read(screens.channels()) == Seen("channels", True, "Windia", False, True, None)


@pytest.mark.parametrize("channel", ALL)
def test_under_the_box_only_the_channels_beside_it_are_read(channel):
    seen = read(screens.channels(ring=channel, box=True))
    assert seen == Seen("channels", True, "Windia", True, True, None if channel in screens.COVERED else channel)


def test_two_rings_are_none():
    both = np.where(screens.channels(ring=9) != screens.channels(), screens.channels(ring=9), screens.channels(ring=27))
    assert read(both).ring is None


def test_half_a_ring_is_none():
    made = screens.channels(ring=27)
    x, y = world_channel.cell(27)
    made[y + 12:y + 40, x - 12:x + 60] = screens.PAPER
    assert read(made).ring is None


@pytest.mark.parametrize("ring, read_as", [(1, 1), (9, 9), (10, 10), (11, None), (18, None), (27, None), (40, None)])
def test_a_channel_must_exist(ring, read_as):
    """Zenith has ten."""
    assert read(screens.channels(ring=ring, world="Zenith")) == Seen("channels", True, "Zenith", False, True, read_as)


def test_channels_that_stand_elsewhere_are_not_read():
    made = screens.channels(ring=27)
    made[400:590, 400:980] = np.roll(made[400:590, 400:980], 6, axis=1)
    seen = read(made)
    assert (seen.world, seen.grid, seen.ring) == ("Windia", False, None)


def test_four_labels_prove_the_channels_and_three_do_not():
    assert read(screens.channels(last=4)).grid is True
    assert read(screens.channels(last=3)) == Seen("channels", True, "Windia", False, False, None)


def test_a_world_that_leafpeek_does_not_know_has_no_name():
    assert read(screens.channels(world="Broa")) == Seen("channels", True, None, False, True, None)


def mixed(made, place, corners, shares):
    """The picture with a mix of pieces at this place, each taken by its share; None among the corners is noise."""
    x, y, width, height = place
    random, total, unit = np.random.default_rng(4), np.zeros((height, width)), None
    for corner, share in zip(corners, shares):
        piece = random.normal(size=(height, width)) if corner is None else world_channel._file()[corner[1]:corner[1] + height, corner[0]:corner[0] + width].astype(float)
        piece -= piece.mean()
        if corner is None:
            piece -= np.vdot(piece, unit) * unit  # nothing of the piece before is left in it
        unit = piece / np.linalg.norm(piece)
        total += share * unit
    made[y:y + height, x:x + width] = np.clip(128 + 25 * total / total.std(), 0, 255).round().astype(np.uint8)[..., None]
    return made


@pytest.mark.parametrize("likeness, known", [(0.93, True), (0.87, False), (0.75, False)])
def test_how_alike_a_sign_and_a_name_must_be(likeness, known):
    shares = (likeness, np.sqrt(1 - likeness ** 2))
    assert read(mixed(screens.channels(), world_channel.NAME, (world_channel.WORLDS["Windia"], None), shares)).world == ("Windia" if known else None)
    assert read(mixed(screens.characters(), world_channel.SIGN, (world_channel.SIGNS["characters"], None), shares)).screen == ("characters" if known else None)


def test_what_is_as_much_one_as_the_other_is_neither():
    """Half of each of these two signs is like both by 0.92."""
    two = [world_channel.SIGNS[name] for name in ("channels", "characters")]
    made = mixed(screens.characters(), world_channel.SIGN, two, (1, 1))
    assert all(world_channel._alike(made, world_channel.SIGN, corner) > world_channel.MATCH for corner in two)
    assert read(made) == Seen(None, False)


@pytest.mark.parametrize("send", [lambda p: p, chrome_like, windows_like], ids=["exact", "browser", "browser on Windows"])
@pytest.mark.parametrize("box", [False, True])
@pytest.mark.parametrize("world", ["Windia", "Zenith"])
def test_a_longer_name_is_another_world(world, box, send):
    """Such as "WINDIA 2"."""
    made = screens.channels(ring=27, world=world, box=box)
    assert read(send(made)).world == world
    made[364:386, 552:556] = (15, 69, 122)  # a stroke in the name's own colour
    assert world_channel._alike(made, world_channel.NAME, world_channel.WORLDS[world]) == pytest.approx(1)
    assert read(send(made)).world is None


@pytest.mark.parametrize("darker, known", [(50, True), (70, False)])
def test_how_even_the_paper_beside_the_name_must_be(darker, known):
    """The box's shadow makes it 31 darker, and a letter 100 or more."""
    made = screens.channels(ring=27)
    x, y, width, height = world_channel.BESIDE
    paper = int(cv2.cvtColor(made[y:y + height, x:x + width], cv2.COLOR_BGR2GRAY).max())
    made[y:y + height, x + 2:x + 6] = paper - darker
    assert read(made).world == ("Windia" if known else None)


def test_the_scroll_between_two_worlds():
    assert read(screens.channels(world=None)) == Seen("channels", True, None, False, False, None)


def test_the_other_screens():
    assert read(screens.login()) == Seen("login")
    assert read(screens.characters()) == Seen("characters")
    assert read(screens.characters(sign="channels")) == Seen("channels", False)  # the sign lags one picture behind
    assert read(screens.characters(sign=None)) == Seen(None, False)


def test_a_covered_sign_over_the_channels_is_still_the_channels():
    assert read(screens.channels(ring=27, sign=None)).screen == "channels"


def test_one_end_of_the_scroll_may_be_covered():
    made = screens.channels(world=None)
    made[272:340, 968:1016] = screens.SKY
    assert read(made).scroll is True


def test_a_scroll_that_cannot_be_told():
    """While it glides into its place."""
    made = screens.characters(sign="channels")
    for ((x, y, width, height), (left, top)) in world_channel.SCROLL:
        piece = world_channel._file()[top:top + height, left:left + width].astype(float)
        noise = np.random.default_rng(3).normal(size=piece.shape) * piece.std()
        made[y:y + height, x:x + width] = np.clip(0.6 * piece + 0.8 * noise + 40, 0, 255).astype(np.uint8)[..., None]
    assert read(made) == Seen("channels", None)


def larger(pixels):
    """Read as the engine does, from the game at 2560 x 1440."""
    pixels = pixels if pixels.shape[1] >= 2560 else large(pixels)
    assert before_play.book_known(pixels) and not before_play.grid_known(pixels)
    return world_channel.read(before_play.book_at(pixels))


@pytest.mark.parametrize("send", [lambda p: p, chrome_like, lambda p: chrome_like(framed(p, 40)), lambda p: chrome_like(doubled(p)), windows_like],
                         ids=["exact", "browser", "title bar", "double size", "browser on Windows"])
def test_at_2560_by_1440_all_but_the_channel_is_read(send):
    """Its places were not measured there, so also a ring in plain sight gives none."""
    def seen(made):
        return larger(send(large(made)))
    for world in world_channel.WORLDS:
        assert seen(screens.channels(ring=9, world=world)) == Seen("channels", True, world)
    assert seen(screens.channels(ring=27, box=True)) == Seen("channels", True, "Windia", True)
    assert seen(screens.channels(world=None)) == Seen("channels", True)
    assert seen(screens.characters("channels")) == Seen("channels", False)
    assert seen(screens.characters()) == Seen("characters") and seen(screens.login()) == Seen("login")


@pytest.mark.parametrize("name", ["Broa", "Windia 2", "Zenith 2"])
def test_at_2560_by_1440_another_world_gives_no_name(name):
    known = name.removesuffix(" 2")
    made = screens.channels(world=known if known in world_channel.WORLDS else name)
    if name != known:
        x, y, width, height = world_channel.BESIDE
        made[y + 3:y + height - 3, x + 2:x + 7] = (40, 60, 90)  # the beginning of what follows
    assert larger(made) == Seen("channels", True)


@pytest.mark.parametrize("ring", [1, 27, 40])
def test_no_label_at_2560_by_1440_gives_a_channel(ring, monkeypatch):
    """Also not if every label were read there: nobody measured where the channels stand."""
    monkeypatch.setattr(world_channel, "_labels", lambda game: list(ALL))
    assert larger(screens.channels(ring=ring)) == Seen("channels", True, "Windia")


def test_a_picture_without_known_places_says_nothing():
    assert world_channel.read(np.zeros((1080, 1920, 3), np.uint8)) == Seen(None)  # not even that the scroll is gone


WINDOWS = {"auto-new-level-digit-20261212-195503": (17, {3, 4, 5, 6, 7}, {7}, range(1, 10)), "auto-new-level-digit-20261213-120948": (16, {4, 5, 6, 7}, {1, 7}, range(1, 10)),
           "auto-new-level-digit-20261213-201726": (18, set(), set(), ()), "character-switch-there-and-back": (18, set(), set(), ())}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("send", [lambda p: p, windows_like], ids=["exact", "browser on Windows"])
@pytest.mark.parametrize("recording", WINDOWS)
def test_the_owner_s_pictures_at_2560_by_1440(recording, send):
    count, named, boxed, channels = WINDOWS[recording]
    frames = sorted((RECORDINGS / recording / "frames").glob("*.png"))
    if not frames:
        pytest.skip("needs the project owner's recordings")
    books = {int(f.stem): book for f in frames if (book := before_play.book_at(pictures.read(f))) is not None}  # only these are sent, which is slow
    seen = {n: world_channel.read(before_play.book_at(send(book))) for n, book in books.items()}
    assert len(seen) == count
    assert {n for n, s in seen.items() if s.world == "Windia"} == named and {s.world for s in seen.values()} <= {"Windia", None}
    assert {n for n, s in seen.items() if s.connecting} == boxed
    assert {n: s.screen for n, s in seen.items()} == {n: "channels" if n in channels else "characters" for n in seen}
    assert not any(s.grid or s.ring for s in seen.values())


def test_the_pieces_show_nothing_of_a_player():
    """Each one is an area of the spec's; whoever cuts them anew looks at them first."""
    assert world_channel._file().shape == (251, 312)
    assert world_channel.ring().shape == (46, 84) and int(world_channel.ring().sum()) == 602


# The real screens, where the owner's recordings are

@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("send", [lambda p: p, chrome_like, lambda p: chrome_like(doubled(p)), windows_like], ids=["exact", "browser", "double size", "browser on Windows"])
@pytest.mark.parametrize("recording, number, seen", [
    (NEW, 1, Seen("login")), (NEW, 49, Seen("channels", False)), (NEW, 60, Seen("channels", True, "Windia", False, True)),
    (NEW, 67, Seen("channels", True, "Windia", True, True)), (NEW, 68, Seen("channels", True)), (NEW, 70, Seen("channels", True)), (NEW, 72, Seen("channels", True)),
    (NEW, 78, Seen("channels", True, "Zenith", False, True)), (NEW, 84, Seen("channels", True, "Zenith", True, True)),
    (NEW, 97, Seen("channels", True, "Windia", False, True, 35)), (NEW, 100, Seen("channels", True, "Windia", False, True, 35)),
    (NEW, 101, Seen("channels", True, "Windia", False, True, 27)), (NEW, 106, Seen("channels", True, "Windia", True, True, 27)),
    (NEW, 107, Seen("channels", False)), (NEW, 108, Seen("characters")), (NEW, 118, Seen("characters")),
    (OLD, 4, Seen("channels", True, "Windia", True, True, 28)), (OLD, 5, Seen("channels", True, "Windia", False, True, 28)), (OLD, 6, Seen("channels", False)),
])
def test_the_real_screens(recording, number, seen, send):
    assert read(send(real(recording, number))) == seen


@pytest.mark.owner_data  # reads the owner's recordings
def test_a_blurred_capture_gives_the_world_and_no_channel():
    """Its labels are too unlike to prove the channels."""
    assert read(real(BLURRED, 536)) == Seen("channels", True, "Windia", True, False, None)


@pytest.mark.timing
@pytest.mark.parametrize("made", [lambda: screens.channels(ring=27), lambda: screens.channels(ring=27, box=True), lambda: screens.channels(world=None)],
                         ids=["ring", "box", "empty scroll"])
@pytest.mark.parametrize("size, reader", [(lambda p: p, read), (large, larger)], ids=["1366 x 768", "2560 x 1440"])
def test_the_whole_reading_takes_at_most_5_ms(made, size, reader):
    pixels, times = size(made()), []
    reader(pixels)
    for _ in range(7):
        began = time.perf_counter()
        reader(pixels)
        times.append(time.perf_counter() - began)
    assert min(times) < 0.005, times


def test_the_ring_s_red_is_neither_the_bars_orange_nor_their_pink():
    colours = np.uint8([[screens.RED, (0, 140, 255), (140, 150, 225), (60, 100, 150)]])
    assert world_channel.red(colours).tolist() == [[True, False, False, False]]
