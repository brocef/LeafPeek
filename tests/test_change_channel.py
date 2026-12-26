"""The game's window "Change Channel": the world and the current channel (work item 2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-...,
part B, criteria 14 and 15), in made windows and in the owner's recording."""

from __future__ import annotations

import change_channel_screens as screens
import cv2
import numpy as np
import pytest
from chrome_like import SENDERS, starts, systems, through_browser

from leafpeek.builtin import change_channel
from leafpeek.builtin.change_channel import ChannelWindow
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import pictures

CHANNELS = range(1, 41)
AT = (60, 40)  # where the made window's title stands in its picture


def shown(window):
    pixels = np.full((window.shape[0] + 80, window.shape[1] + 120, 3), 90, np.uint8)
    pixels[AT[1]:AT[1] + window.shape[0], AT[0]:AT[0] + window.shape[1]] = window
    return pixels


def read(pixels, browser=False):
    return analyse(pixels, [change_channel.EXTENSION], browser=browser)["channel_window"]


def windia(channel):
    return ChannelWindow("Windia", channel)


@pytest.mark.parametrize("channel", CHANNELS)
def test_each_channel_reads_as_itself_alone_and_with_another_one_clicked(channel):
    assert read(shown(screens.window(channel))).value == windia(channel)
    for clicked in {1, channel % 40 + 1, 40} - {channel}:
        assert read(shown(screens.window(channel, clicked))).value == windia(channel)
        assert read(shown(screens.window(channel, clicked, under_mouse=(channel + 5) % 40 + 1))).value == windia(channel)


@pytest.mark.parametrize("browser", [False, True])
def test_a_lighter_button_may_be_the_dark_one_under_the_mouse(browser):
    """On 28, with 18 clicked and the mouse back over 28: nobody has seen that button, and if the game draws it as any other one, 18 would be read."""
    for under_mouse in (28, 5):
        assert read(shown(screens.window(18, under_mouse=under_mouse)), browser).reason == "covered"


def test_two_dark_buttons_give_nothing():
    window = screens.window(28, 18)
    window[screens.place(5)] = window[screens.place(28)]
    assert read(shown(window)).reason == "covered"


def test_two_windows_give_nothing():
    one = shown(screens.window(28))
    assert read(np.vstack([one, one])).reason == "not_open"


@starts
@systems
def test_in_a_browser_s_pictures_at_double_size(system, start):
    for channel in CHANNELS:
        for clicked in (None, channel % 40 + 1):
            seen = through_browser(shown(screens.window(channel, clicked, clicked and (channel + 5) % 40 + 1)), *start, seed=channel, system=system)
            assert read(seen, browser=True).value == windia(channel)


@starts
@systems
def test_in_a_browser_s_pictures_at_normal_size(system, start):
    for channel in CHANNELS:
        for clicked in (None, channel % 40 + 1):
            seen = SENDERS[system](shown(screens.window(channel, clicked)), *start, noise=1.0, seed=channel)
            assert read(seen, browser=True).value == windia(channel)


@systems
def test_a_browser_s_window_is_found_at_every_column(system):
    """Its two bars are looked for in every 16th column first."""
    window = screens.window(28)
    for left in range(17):
        for edge in (0, 40):  # also with the window's right side at the picture's edge
            pixels = np.full((window.shape[0] + 40, left + window.shape[1] + edge, 3), 90, np.uint8)
            pixels[20:20 + window.shape[0], left:left + window.shape[1]] = window
            assert read(SENDERS[system](pixels, noise=1.0), browser=True).value == windia(28), (left, edge)


def test_a_browser_s_picture_without_the_two_bars_is_not_searched(monkeypatch):
    monkeypatch.setattr(change_channel, "_title", lambda: pytest.fail("searched"))
    one_bar = np.full((300, 700, 3), change_channel.UNDER_TITLE[0], np.uint8)
    for pixels in (one_bar, np.zeros((768, 1366, 3), np.uint8), np.zeros((20, 700, 3), np.uint8), np.zeros((300, 40, 3), np.uint8)):
        assert read(pixels, browser=True).reason == "not_open"


@pytest.mark.parametrize("cover", [(90, 90, 90), (255, 255, 255), change_channel.CURRENT, change_channel.OTHER, change_channel.PLAIN], ids=["ground", "white", "blue", "dark", "plain"])
@pytest.mark.parametrize("browser", [False, True])
def test_a_covered_button_leaves_the_channel_unknown(cover, browser):
    """None is dark, so the covered one can be the current one, and the blue one only clicked."""
    for current, clicked, covered in ((28, None, 5), (28, 18, 28), (28, None, 28), (1, 40, 1)):
        window = screens.window(current, clicked)
        window[screens.place(covered)] = cover
        assert read(shown(window), browser).value is None, (current, clicked, covered)


def test_a_cover_over_other_buttons_does_not_hide_the_dark_one():
    window = screens.window(28, 18)
    window[screens.place(5)] = window[screens.place(18)] = 90
    assert read(shown(window)).value == windia(28)


def test_half_a_button_is_never_another_channel():
    """A cover over any part of the current one, with another one clicked or not."""
    for clicked in (None, 18):
        for left in range(0, 68, 4):
            for wide in (12, 24, 40, 68):
                window = screens.window(28, clicked)
                window[screens.place(28)][:, left:left + wide] = 90
                assert read(shown(window)).value in (None, windia(28))


def test_the_pointer_s_hand_anywhere_on_the_window():
    hand = pictures.read(str(TEMPLATES / "pointer-hand" / "pointing.png"), cv2.IMREAD_UNCHANGED)
    solid = hand[..., 3] > 0
    height, width = solid.shape
    known = 0
    for clicked in (None, 18):
        made = shown(screens.window(28, clicked))
        for y in range(AT[1] - 20, made.shape[0] - height, 9):
            for x in range(AT[0] - 20, made.shape[1] - width, 11):
                pixels = made.copy()
                pixels[y:y + height, x:x + width][solid] = hand[..., :3][solid]
                found = read(pixels).value
                assert found in (None, windia(28)), (clicked, x, y)
                known += found is not None
    assert known > 1000


def test_a_world_whose_name_is_not_known_gives_nothing():
    x, y, width, height = change_channel.NAME
    longer, other, covered = (screens.window(28) for _ in range(3))
    cv2.putText(longer, "2", (x + change_channel.NAME_ENDS + 2, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255))
    other[y:y + height, x:x + width] = other[y, -1]
    cv2.putText(other, "ZENITH", (x, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255))
    covered[y:y + height, x:x + 12] = 90
    for window in (longer, other, covered):
        assert read(shown(window)).reason == "unknown_world"
        assert read(through_browser(shown(window)), browser=True).reason == "unknown_world"


def test_no_window_and_one_that_reaches_over_the_edge():
    assert read(np.zeros((300, 700, 3), np.uint8)).reason == "not_open"
    assert read(shown(screens.window(28))[:200]).reason == "off_screen"


def test_its_value_makes_no_events():
    assert next(d for d in change_channel.EXTENSION.values if d.name == "channel_window").announced is False


WINDOW = {**dict.fromkeys([*range(12, 17), *range(31, 35), *range(39, 43)], 28), **dict.fromkeys(range(52, 66), 18)}
UNDER_MOUSE = {13, 14, 15, 32, 33, 34, 41, 53, 60, 61, 65}  # the mouse is over another button and none is dark, so they do not tell the channel


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_owner_s_recording():
    """Criterion 14: in pictures 16 and 42 another channel is clicked, and from 58 on the window stands elsewhere."""
    seen = {n: read(cv2.imread(str(path))) for n, path in enumerate(screens.frames())}
    assert {n: one.value for n, one in seen.items() if one.value is not None} == {n: windia(channel) for n, channel in WINDOW.items() if n not in UNDER_MOUSE}
    assert {one.reason for n, one in seen.items() if n not in WINDOW} == {"not_open"} and {seen[n].reason for n in UNDER_MOUSE} == {"covered"}


@pytest.mark.owner_data  # reads the owner's recordings
@systems
def test_the_owner_s_recording_as_a_browser_sends_it(system):
    paths = screens.frames()
    for n in (12, 13, 16, 33, 42, 52, 53, 58, 65):
        pixels, known = cv2.imread(str(paths[n])), None if n in UNDER_MOUSE else windia(WINDOW[n])
        assert read(SENDERS[system](pixels), browser=True).value == known, n
        assert read(through_browser(pixels, 1, 0, system=system), browser=True).value == known, n


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_engine_s_readers_find_it_in_a_doubled_picture():
    pixels = cv2.imread(str(screens.frames()[42]))
    assert analyse(pixels.repeat(2, 0).repeat(2, 1), BUILT_IN_EXTENSIONS)["channel_window"].value == windia(28)
