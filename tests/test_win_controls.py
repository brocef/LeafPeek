"""The Windows overlay's hit test, mouse messages and drags (part 3, acceptance criterion 3). Pure: runs on any computer."""

from __future__ import annotations

import pytest

from leafpeek.overlay import Box, Button, Dialog, Text
from leafpeek.platform.win import controls
from leafpeek.platform.win.controls import Drag, action


class Pressed:
    """A button that records its press and drags."""

    def __init__(self, x=0, y=0, width=50, height=20, text="b"):
        self.calls = []
        self.button = Button(x, y, width, height, text, lambda: self.calls.append("press"),
                             drag=lambda dx, dy, done: self.calls.append((dx, dy, done)))


def button(x, y, width=50, height=20, text="b"):
    return Button(x, y, width, height, text, lambda: None)


def test_a_click_on_a_dialog_s_button_gives_that_button_even_over_another_button():
    under = button(100, 100, text="under")
    inner = button(100, 100, text="inner")
    dialog = Dialog(90, 90, 200, 100, (Text(95, 95, "t"), inner))
    assert controls.hit([under, dialog], 110, 110, 1.0) is inner


def test_a_click_on_a_dialog_s_background_gives_the_dialog_even_over_a_button():
    under = button(100, 150)
    dialog = Dialog(90, 90, 200, 100, (button(100, 100),))
    assert controls.hit([under, dialog], 120, 160, 1.0) is dialog
    assert controls.hit([under, dialog], 289, 189, 1.0) is dialog and controls.hit([under, dialog], 290, 189, 1.0) is None


def test_a_click_on_a_button_outside_a_dialog_gives_it_and_anywhere_else_nothing():
    first, second = button(10, 10, text="first"), button(200, 10, text="second")
    dialog = Dialog(90, 90, 100, 100)
    assert controls.hit([first, second, dialog, Box(0, 0, 400, 300)], 20, 15, 1.0) is first
    assert controls.hit([first, second, dialog], 249, 29, 1.0) is second
    assert controls.hit([first, second, dialog], 250, 29, 1.0) is None and controls.hit([first, second, dialog], 70, 70, 1.0) is None
    assert controls.hit([], 5, 5, 1.0) is None


def test_of_two_overlapping_buttons_the_click_goes_to_the_first_as_painted_on_top():
    first, second = button(100, 100, text="first"), button(110, 100, text="second")
    assert controls.hit([first, second], 120, 110, 1.0) is first
    assert controls.hit([first, second], 155, 110, 1.0) is second
    inner_first, inner_second = button(100, 100, text="a"), button(110, 100, text="b")
    assert controls.hit([Dialog(0, 0, 300, 300, (inner_first, inner_second))], 120, 110, 1.0) is inner_first


def test_the_hit_test_follows_the_scale():
    target = button(10, 10)
    assert controls.hit([target], 25, 25, 2.0) is target and controls.hit([target], 15, 15, 2.0) is None


@pytest.mark.parametrize(("message", "flags", "active", "expected"), [
    (controls.WM_LBUTTONDOWN, 1, False, "press"),
    (controls.WM_LBUTTONDOWN, 1, True, "press"),
    (controls.WM_MOUSEMOVE, controls.MK_LBUTTON, True, "move"),
    (controls.WM_MOUSEMOVE, 0, True, "end"),  # the button was let go where we did not hear it
    (controls.WM_MOUSEMOVE, controls.MK_LBUTTON, False, None),
    (controls.WM_MOUSEMOVE, 0, False, None),
    (controls.WM_LBUTTONUP, 0, True, "release"),
    (controls.WM_LBUTTONUP, 0, False, "drop"),
    (controls.WM_CAPTURECHANGED, 0, True, "end"),
    (controls.WM_CAPTURECHANGED, 0, False, None),
    (controls.WM_RBUTTONDOWN, 2, False, "drop"),
    (controls.WM_MBUTTONUP, 0, True, "drop"),
    (controls.WM_LBUTTONDBLCLK, 1, False, "drop"),
    (controls.WM_MOUSEWHEEL, 0, False, "drop"),
    (controls.WM_MOUSEHWHEEL, 0, False, "drop"),
    (0x0084, 0, False, None),  # WM_NCHITTEST: Windows' own handling
])
def test_what_each_mouse_message_does(message, flags, active, expected):
    assert action(message, flags, active) == expected


def test_a_press_two_moves_and_a_release_press_once_and_drag_in_the_game_s_pixels():
    held, drag = Pressed(), Drag()
    drag.press(held.button, 500, 300)
    assert drag.active and held.calls == ["press"]
    drag.move(510, 290, 2.0)
    assert drag.moved
    drag.move(540, 320, 2.0)
    drag.release(550, 330, 2.0)
    assert held.calls == ["press", (5.0, -5.0, False), (20.0, 10.0, False), (25.0, 15.0, True)]
    assert not drag.active
    drag.end()  # nothing more once it has ended
    assert len(held.calls) == 4


def test_a_lost_capture_hide_or_close_ends_a_drag_once_at_its_last_position():
    held, drag = Pressed(), Drag()
    drag.press(held.button, 0, 0)
    drag.move(30, 40, 1.0)
    drag.end()
    drag.end()
    assert held.calls == ["press", (30.0, 40.0, False), (30.0, 40.0, True)] and not drag.active


def test_a_move_without_the_left_button_ends_the_drag_with_done():
    held, drag = Pressed(), Drag()
    drag.press(held.button, 0, 0)
    drag.move(4, 4, 1.0)
    assert action(controls.WM_MOUSEMOVE, 0, drag.active) == "end"
    drag.end()
    assert held.calls[-1] == (4.0, 4.0, True)


def test_a_new_press_first_ends_a_drag_still_under_way():
    first, second, drag = Pressed(), Pressed(), Drag()
    drag.press(first.button, 0, 0)
    drag.move(3, 0, 1.0)
    drag.press(second.button, 100, 100)
    assert first.calls[-1] == (3.0, 0.0, True) and second.calls == ["press"] and drag.button is second.button


def test_the_drag_floor_is_on_from_the_press_until_the_drag_ends():
    held, drag = Pressed(), Drag()
    assert not drag.active
    drag.press(held.button, 0, 0)
    assert drag.active
    drag.move(1, 1, 1.0)
    assert drag.active
    drag.release(1, 1, 1.0)
    assert not drag.active


def test_a_button_without_a_drag_is_only_pressed():
    pressed = []
    plain = Button(0, 0, 10, 10, "b", lambda: pressed.append(1))
    drag = Drag()
    drag.press(plain, 0, 0)
    drag.move(5, 5, 1.0)
    drag.release(5, 5, 1.0)
    assert pressed == [1]


# A scrolling card's body (the Development panel item, spec criterion 15)

def _area(x=10, y=40, width=200, height=150):
    from leafpeek.overlay import ScrollArea
    turns = []
    return ScrollArea(x, y, width, height, turns.append), turns


def test_a_press_in_a_scroll_area_is_taken_on_its_buttons_it_presses_them_and_outside_it_is_the_game_s():
    area, _ = _area()
    inside = button(20, 60, text="inside")
    shapes = [area, inside]
    assert controls.hit(shapes, 100, 150, 1.0) is area  # taken, and nothing done with it
    assert controls.hit(shapes, 30, 70, 1.0) is inside
    assert controls.hit(shapes, 300, 150, 1.0) is None and controls.hit(shapes, 100, 30, 1.0) is None
    assert controls.hit(shapes, 209, 189, 1.0) is area and controls.hit(shapes, 210, 189, 1.0) is None


def test_a_dialog_over_a_scroll_area_takes_the_press_and_the_wheel():
    area, _ = _area()
    dialog = Dialog(100, 100, 200, 100)
    assert controls.hit([area, dialog], 150, 150, 1.0) is dialog
    assert controls.wheel_at([area, dialog], 150, 150, 1.0) is None and controls.wheel_at([area, dialog], 50, 50, 1.0) is area


def test_the_wheel_goes_to_the_scroll_area_under_the_pointer_and_nowhere_else():
    area, _ = _area()
    inside = button(20, 60)
    assert controls.wheel_at([area, inside], 30, 70, 1.0) is area and controls.wheel_at([area, inside], 100, 150, 1.0) is area
    assert controls.wheel_at([area, inside], 300, 150, 1.0) is None and controls.wheel_at([inside], 30, 70, 1.0) is None
    assert controls.wheel_at([area], 400, 300, 2.0) is area and controls.wheel_at([area], 420, 300, 2.0) is None  # at scale 2


def test_a_wheel_message_s_steps_are_its_signed_turn_over_120_positive_toward_the_player():
    assert controls.wheel_steps(120 << 16) == -1 and controls.wheel_steps(((-240) & 0xFFFF) << 16 | 0x0008) == 2
    assert controls.wheel_steps(60 << 16) == -0.5
