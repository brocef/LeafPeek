"""The settings window: its layout on its own (plan step 5), then as `Screen` draws it and what its buttons do (plan step 7)."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from leafpeek.host import settings_window as window
from leafpeek.host.screen import Group
from leafpeek.host.settings_window import Controls, SettingsWindow
from leafpeek.overlay import Box, Button, Dialog, Line, Text

LONG = ("the game's window could not be read because the screen recording permission was taken away while LeafPeek was running, "
        "so nothing can be drawn until it is given back in System Settings and LeafPeek is started again by the player")


@dataclass(frozen=True)
class Plugin:
    name: str
    title: str
    on: bool = True
    problem: str = ""
    shown: bool = True
    groups: tuple = ()


EIGHT = tuple(Group(name, f"What {name} means. " * 6, number % 2 == 0) for number, name in enumerate(
    ("inventory", "shops", "player_shops", "descriptions", "gain_messages", "read_areas", "recent_events", "a_very_long_name_of_a_group")))


def plugins(count):
    return [Plugin(f"p{i}", f"Plugin {i}") for i in range(count)]


def drawn(win, shown, scale=1, **controls):
    if not win.open:
        win.toggle()
    return win.dialog(100 * scale, 50 * scale, scale, shown, Controls(**controls))


def buttons(dialog):
    return [s for s in dialog.contents if isinstance(s, Button)]


def button(dialog, text):
    return next(b for b in buttons(dialog) if b.text == text)


def texts(dialog):
    return [s.text for s in dialog.contents if isinstance(s, Text)]


def right_and_bottom(shape):
    if isinstance(shape, Text):
        return shape.x + len(shape.text) * window.LETTER * shape.size, shape.y + shape.size
    if isinstance(shape, Line):
        return max(shape.x1, shape.x2), max(shape.y1, shape.y2)
    return shape.x + shape.width, shape.y + shape.height


def inside(dialog):
    for shape in dialog.contents:
        right, bottom = right_and_bottom(shape)
        x, y = (shape.x1, shape.y1) if isinstance(shape, Line) else (shape.x, shape.y)
        assert dialog.x <= x and dialog.y <= y and right <= dialog.x + dialog.width + 1e-9 and bottom <= dialog.y + dialog.height + 1e-9, shape
    return True


CORE = ("Configure", "Open logs", "Report issue", "Hide all drawings", "Shut down", "View screenshots", "Capture", "−", "+")


def core_places(dialog):
    """The places of the core's own buttons, from − to Shut down."""
    found = buttons(dialog)
    return [(b.text, b.x, b.y, b.width) for b in found[[b.text for b in found].index("−"):]]


@pytest.mark.parametrize("scale", [1, 2])
def test_the_window_has_a_fixed_size_whatever_the_plugins_and_their_problems(scale):
    """Criterion 3, the layout's half."""
    seen = set()
    for shown in (plugins(0), plugins(1), plugins(5), plugins(7), [Plugin("a", "A", False, "a short problem")], [Plugin("a", "A", False, LONG)],
                  [Plugin("a", "A", groups=EIGHT[:1])], [Plugin("a", "A", groups=EIGHT)]):
        for size in (0.6, 1.0, 2.5):
            dialog = drawn(SettingsWindow(), shown, scale, text_size=size, capture=True)
            assert inside(dialog) and dialog.width == 300 * scale
            seen.add((dialog.height, tuple(core_places(dialog))))
    assert len(seen) == 1 and next(iter(seen))[0] == window.height(True) * scale


def test_a_long_problem_is_shown_in_three_rows_ending_in_an_ellipsis():
    dialog = drawn(SettingsWindow(), [Plugin("a", "A", False, LONG)])
    rows = [s for s in dialog.contents if isinstance(s, Text) and s.colour == window.RED]
    assert len(rows) == 3 and rows[-1].text.endswith("…") and rows[0].text.startswith("A: the game's window")
    assert all(len(r.text) <= window.FITS for r in rows)


def test_the_height_locally_and_remotely():
    """With room for a plugin's eight groups, it still fits below the dock (36 pixels) in the game's smallest window, 800 x 600."""
    assert window.height(True) == 536 <= 600 - 36 and window.height(False) == 516
    for count in (0, 7):
        remote = drawn(SettingsWindow(), plugins(count), capture=False)
        assert remote.height == 516 and inside(remote)
        names = [b.text for b in buttons(remote)]
        assert "Capture" not in names and "View screenshots" not in names and names.count("Configure") == 1 + (count > 0)
        assert drawn(SettingsWindow(), plugins(count), capture=True).height == 536


def test_each_plugin_row_says_its_title_at_the_left_and_its_state_at_the_right():
    """Criterion 5."""
    shown = [Plugin("a", "Alpha"), Plugin("b", "Beta", shown=False), Plugin("c", "Gamma", False, LONG), Plugin("d", "Delta", False)]
    win = SettingsWindow()
    dialog = drawn(win, shown)
    rows = buttons(dialog)[2:6]
    assert [(r.text, r.detail[:5]) for r in rows] == [("▸ Alpha", "on"), ("Beta", "on, h"), ("Gamma", "off: "), ("Delta", "off")]
    assert rows[1].detail == "on, hidden" and rows[2].detail.endswith("…") and rows[2].detail.startswith("off: the game")
    assert len(rows[2].text) + len(rows[2].detail) <= (300 - 16) / (window.LETTER * window.LETTERS)
    assert not any(t.startswith("Gamma:") for t in texts(dialog))  # the first is chosen, and has no problem
    rows[2].press()
    dialog = drawn(win, shown)
    assert [r.text for r in buttons(dialog)[2:6]] == ["Alpha", "Beta", "▸ Gamma", "Delta"]
    assert any(t.startswith("Gamma: the game") for t in texts(dialog))  # the chosen one's problem, under the list
    assert [b.text for b in buttons(dialog)[6:11]] == ["Configure", "Start", "Open logs", "Report issue", "Show on game"]


def test_a_plugin_that_leaves_the_view_gives_the_choice_back_to_the_first():
    win = SettingsWindow()
    drawn(win, plugins(3))
    win.choose("p2")
    assert buttons(drawn(win, plugins(3)))[4].text == "▸ Plugin 2"
    assert buttons(drawn(win, plugins(2)))[2].text == "▸ Plugin 0"


def test_reopening_chooses_the_first_again():
    win = SettingsWindow()
    drawn(win, plugins(3))
    win.choose("p1")
    win.toggle()
    win.toggle()
    assert buttons(drawn(win, plugins(3)))[2].text == "▸ Plugin 0"


def listed(dialog):
    return [b.text.removeprefix("▸ ") for b in buttons(dialog) if b.text.removeprefix("▸ ").startswith("Plugin")]


def test_the_list_scrolls_with_its_arrows_and_never_past_either_end():
    """Criterion 6."""
    win = SettingsWindow()
    dialog = drawn(win, plugins(7))
    assert listed(dialog) == [f"Plugin {i}" for i in range(5)] and {"▴", "▾"} <= {b.text for b in buttons(dialog)}
    for _ in range(3):  # the third changes nothing
        button(drawn(win, plugins(7)), "▾").press()
    assert listed(drawn(win, plugins(7))) == [f"Plugin {i}" for i in range(2, 7)]
    button(drawn(win, plugins(7)), "▴").press()
    assert listed(drawn(win, plugins(7))) == [f"Plugin {i}" for i in range(1, 6)]
    for _ in range(3):
        button(drawn(win, plugins(7)), "▴").press()
    assert listed(drawn(win, plugins(7)))[0] == "Plugin 0"
    assert not {"▴", "▾"} & {b.text for b in buttons(drawn(SettingsWindow(), plugins(5)))}


def test_with_no_plugins_the_list_says_so_and_has_no_plugin_buttons():
    dialog = drawn(SettingsWindow(), [])
    assert window.NO_PLUGINS in texts(dialog)
    assert [b.text for b in buttons(dialog)].count("Configure") == 1 and "Stop" not in [b.text for b in buttons(dialog)]


def test_the_shape_has_no_wheel_function():
    assert not hasattr(Dialog(0, 0, 1, 1), "wheel") and not hasattr(Dialog(0, 0, 1, 1), "scroll")


def test_a_plugin_without_shown_or_started_is_drawn_from_on():
    """Criterion 9, the drawing's half: a plugin of a view that leaves `shown` out."""

    @dataclass(frozen=True)
    class Bare:
        name: str
        title: str
        on: bool
        problem: str = ""

    win, sent = SettingsWindow(), []
    dialog = win.dialog(0, 0, 1, [Bare("a", "A", True), Bare("b", "B", False)], Controls())
    assert [(b.text, b.detail) for b in buttons(dialog)[2:4]] == [("▸ A", "on"), ("B", "off")]
    assert [b.text for b in buttons(dialog)[4:7]] == ["Configure", "Stop", "Open logs"]
    win.choose("b")
    dialog = win.dialog(0, 0, 1, [Bare("a", "A", True), Bare("b", "B", False)], Controls(start=lambda *given: sent.append(given), show=lambda *given: sent.append(given)))
    button(dialog, "Start").press()
    button(dialog, "Show on game").press()
    assert sent == [("b", True), ("b", None, False)]


def test_each_group_has_a_switch_whose_meaning_is_shown_once_it_is_pressed():
    called, win = [], SettingsWindow()
    shown = [Plugin("a", "A", groups=EIGHT), Plugin("b", "B")]
    dialog = drawn(win, shown, show=lambda *given: called.append(given))
    switches = {b.text: b for b in buttons(dialog) if b.detail in ("on", "off")}
    assert list(switches) == ["▸ A", "B", "Show on game", "Inventory", "Shops", "Player shops", "Descriptions", "Gain messages", "Read areas", "Recent events", "A very long na…"]
    assert [switches[name].detail for name in ("Show on game", "Inventory", "Shops")] == ["on", "on", "off"]
    places = [(b.x, b.y) for name, b in switches.items() if name not in ("▸ A", "B", "Show on game")]
    assert len(set(places)) == 8 and len({x for x, _ in places}) == 2 and all(b.y < button(dialog, "−").y for b in switches.values())
    assert not any("means" in t for t in texts(dialog))
    switches["Shops"].press()
    assert called == [("a", "shops", True)]
    said = [t for t in texts(drawn(win, shown)) if "means" in t]
    assert 1 <= len(said) <= window.PROBLEM_ROWS and said[0].startswith("What shops means.")
    assert any(t.startswith("A: broken") for t in texts(drawn(win, [Plugin("a", "A", problem="broken", groups=EIGHT)])))  # a problem comes first
    win.choose("a")
    assert not any("means" in t for t in texts(drawn(win, shown)))
    button(drawn(win, shown), "Show on game").press()
    assert " ".join(texts(drawn(win, shown))).count("goes on working") == 1


def test_a_plugin_without_groups_has_no_switch_but_show_on_game():
    assert [b.text for b in buttons(drawn(SettingsWindow(), [Plugin("a", "A")])) if b.detail in ("on", "off")] == ["▸ A", "Show on game"]


def test_the_overlay_s_own_things_stand_together_between_the_plugin_s_and_the_core_s():
    dialog = drawn(SettingsWindow(), [Plugin("a", "A", groups=EIGHT)], capture=True, page=True)
    at = {s.text: s.y for s in dialog.contents if isinstance(s, Text)}
    top, bottom = at["On this overlay"], at["LeafPeek"]
    between = {b.text for b in buttons(dialog) if top <= b.y + 5 < bottom}
    assert {"Hide all drawings", "Show on game", "Recent events", "−", "+", "Capture", "▾", "0 s", "▴"} <= between and top < at["Text size"] < bottom
    assert not {"Configure", "Stop", "Open logs", "Report issue", "Shut down", "View screenshots", "Open web UI"} & between


def test_the_buttons_call_what_they_were_given():
    called = []
    record = lambda *given: called.append(given)  # noqa: E731
    controls = dict(start=record, show=record, open=record, resize=record, press_capture=lambda: called.append("capture"), set_delay=record,
                    hide_all=lambda: called.append("hide all"), shut_down=lambda: called.append("shut down"), capture=True, delay=3)
    dialog = drawn(SettingsWindow(), [Plugin("a", "A", True, shown=False)], **controls)
    for text in ("Configure", "Stop", "Show on game", "Open logs", "Report issue", "Hide all drawings", "−", "+", "Capture", "▾", "3 s", "▴", "View screenshots",
                 "Shut down"):
        button(dialog, text).press()
    core = [b for b in buttons(dialog) if b.text in ("Configure", "Open logs", "Report issue")][3:]
    for b in core:
        b.press()
    assert called == [("configure", "a"), ("a", False), ("a", None, True), ("logs", "a"), ("report", "a"), "hide all",
                      (pytest.approx(1 / 1.15),), (1.15,), "capture", (-1,), (None,), (1,), ("screenshots", "core"), "shut down",
                      ("configure", "core"), ("logs", "core"), ("report", "core")]


def test_the_title_bar_drags_and_the_close_button_closes():
    dragged, win = [], SettingsWindow()
    dialog = drawn(win, [], drag=lambda *given: dragged.append(given))
    title = button(dialog, window.TITLE)
    assert (title.x, title.y) == (dialog.x, dialog.y)
    title.dragged(40, 30, True)
    assert dragged == [(40, 30, True)]
    button(dialog, "✕").press()
    assert not win.open


def test_the_text_size_is_a_percentage_and_does_not_change_the_window():
    sizes = {}
    for size in (0.6, 1.0, 1.15, 2.5):
        dialog = drawn(SettingsWindow(), plugins(2), text_size=size)
        sizes[size] = [(s.x, s.y, getattr(s, "width", 0), getattr(s, "size", 0)) for s in dialog.contents if not isinstance(s, Line)]
        assert f"{round(size * 100)}%" in texts(dialog)
    assert len({tuple(v) for v in sizes.values()}) == 1


def test_the_notice_is_wrapped_into_its_rows():
    sentence = "~/LeafPeekData/settings/core.yaml does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot"
    dialog = drawn(SettingsWindow(), [], notice=sentence)
    rows = [s.text for s in dialog.contents if isinstance(s, Text) and s.colour == window.RED]
    assert " ".join(rows) == sentence and len(rows) <= window.NOTICE_ROWS and inside(dialog)


def test_no_shape_but_the_window_s_own_is_inside():
    assert not any(isinstance(s, (Dialog, Box)) for s in drawn(SettingsWindow(), plugins(3)).contents)


def test_the_problem_rows_lie_one_under_another_above_the_plugin_buttons():
    dialog = drawn(SettingsWindow(), [Plugin("a", "A", False, LONG)])
    rows = [s.y for s in dialog.contents if isinstance(s, Text) and s.colour == window.RED]
    assert rows == sorted(set(rows)) and len(rows) == 3 and rows[-1] + 11 <= button(dialog, "Configure").y


def test_no_button_moves_when_capture_waits_or_shut_down_asks_again():
    def places(**given):
        return [(b.x, b.width) for b in buttons(drawn(SettingsWindow(), plugins(1), capture=True, **given))]
    assert places() == places(capture_text="Cancel capture", delay=30) == places(shut_down_text="Click again to shut down")


# As `Screen` draws it (plan step 7). `Display` is the overlay's helper from tests/test_host.py.

import json  # noqa: E402
import time  # noqa: E402

from leafpeek.host.targets import ISSUES, LocalTargets, RemoteTargets  # noqa: E402
from test_host import DRAWN_BOX, Display, flat, plugin  # noqa: E402

SMALL = (1366, 768)


def test_the_dock_holds_the_mark_a_chip_settings_and_hide_and_the_notice_goes_below_it():
    """Criterion 1, since the new overlay layout: the dock, drawn last, holds the mark, a chip per plugin, Settings and Hide; a
    notice is its own line below it."""
    screen = Display([plugin("One", [[("Go", "go")], [("hello",)]])], capture=lambda: None)
    shapes = screen.now(("saving a recording", "info"), SMALL)
    pressed = [s for s in shapes if isinstance(s, Button)]
    assert [b.text for b in pressed[-4:]] == ["", "One", "Settings", "Hide"] and pressed[-4].drag  # the mark drags the dock
    assert [b.text for b in pressed] == ["One", "Go", "", "One", "Settings", "Hide"]  # the card's title bar and button first
    assert "saving a recording" in [s.text for s in shapes if isinstance(s, Text)]
    assert not {"−", "+", "Capture", "Shut down", "One: on"} & {s.text for s in shapes if isinstance(s, Button)}


def test_settings_opens_and_closes_the_one_window():
    """Criterion 2."""
    screen = Display([plugin("One", [])])
    assert screen.window(SMALL) is None
    screen.press("Settings", SMALL)
    assert [type(s) for s in screen.now(picture=SMALL)].count(Dialog) == 1 and "✕" in [b.text for b in buttons(screen.window(SMALL))]
    screen.press("Settings", SMALL)
    assert screen.window(SMALL) is None
    screen.press("Settings", SMALL)
    screen.press("✕", SMALL)
    assert screen.window(SMALL) is None and Display([plugin("One", [])]).window(SMALL) is None


def test_the_window_is_drawn_last_and_does_not_change_with_the_text_size():
    """Criterion 3, the screen's half."""
    screen = Display([plugin("One", [[("hello",)]], [Box(1, 2, 3, 4)])])
    screen.press("Settings", SMALL)
    seen = set()
    for size in (0.6, 1.0, 2.5):
        screen._own.text_size = size
        shapes = screen.now(picture=SMALL)
        assert isinstance(shapes[-1], Dialog) and inside(shapes[-1])
        seen.add((shapes[-1].x, shapes[-1].y, shapes[-1].width, shapes[-1].height))
    assert len(seen) == 1 and next(iter(seen))[2] == 300


@pytest.mark.parametrize("scale", [1, 2])
def test_the_title_bar_moves_the_window_which_opens_there_again(tmp_path, scale):
    """Criterion 4."""
    picture = (1366 * scale, 768 * scale)
    screen = Display([plugin("One", [])], tmp_path / "overlay.json", scale=scale)
    screen.press("Settings", picture)
    before = screen.window(picture)
    assert (before.x, before.y) == (182 * scale, 36 * scale)  # just below the dock's left end: the dock is 6 u down and 26 u high
    title = button(before, window.TITLE)
    title.dragged(20 * scale, 10 * scale, False)
    title.dragged(40 * scale, 30 * scale, True)  # always from where it was pressed
    after = screen.window(picture)
    moved = [(s.x, s.y) if not isinstance(s, Line) else (s.x1, s.y1) for s in (after, *after.contents)]
    was = [(s.x, s.y) if not isinstance(s, Line) else (s.x1, s.y1) for s in (before, *before.contents)]
    assert moved == [(x + 40 * scale, y + 30 * scale) for x, y in was]
    saved = json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))["places"]
    assert saved["x".join(map(str, picture))]["core"] == [222, 66]
    again = Display([plugin("One", [])], tmp_path / "overlay.json", scale=scale)
    again.press("Settings", picture)
    assert (again.window(picture).x, again.window(picture).y) == (after.x, after.y)
    small = again.window((700 * scale, 300 * scale))  # a picture smaller than the window: its top-left corner stays inside
    assert small.x >= 0 and small.y == 0 and small.x + small.width <= 700 * scale


def test_stop_and_start_are_sent_for_the_chosen_plugin_and_show_on_game_is_kept_here(tmp_path):
    """Criterion 7."""
    screen = Display([plugin("One", []), {**plugin("Two", []), "on": False}], tmp_path / "overlay.json", chosen={"shown": {"Two": False}})
    screen.press("Stop", SMALL)
    assert screen.sent[0] == {"type": "setting", "owner": "One", "name": "started", "value": False}
    win = screen.window(SMALL)
    button(win, "Show on game").press()
    assert screen.window(SMALL) is not None
    button(win, "Two").press()
    win = screen.window(SMALL)
    button(win, "Start").press()
    button(win, "Show on game").press()
    assert screen.sent == [{"type": "setting", "owner": "One", "name": "started", "value": False}, {"type": "setting", "owner": "Two", "name": "started", "value": True}]
    assert json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))["settings"]["shown"] == {"One": False, "Two": True}


def test_the_text_size_percentage_and_its_limits():
    """Criterion 8."""
    for start, text, sent in ((1.0, "+", 1.15), (2.5, "+", 2.5), (0.6, "−", 0.6)):
        screen = Display([], chosen={"text_size": start})
        screen.press("Settings", SMALL)
        assert f"{round(start * 100)}%" in [s.text for s in flat(screen.now(picture=SMALL)) if isinstance(s, Text)]
        screen.press(text, SMALL)
        assert screen.sent == [{"type": "text_size", "size": sent}] and screen.text_size == sent


def test_a_view_that_leaves_things_out_is_drawn_with_the_defaults():
    """Criterion 9, through `Screen`."""
    screen = Display([], capture=lambda: None)
    screen.view = {"picture": None, "scale": 1, "status_bar": None, "notice": "",
                   "plugins": [{**plugin("On", []), "on": True}, {**plugin("Off", []), "on": False}]}  # no settings, shown or started
    screen.press("Settings", SMALL)
    shapes = flat(screen.now(picture=SMALL))
    texts_ = [s.text for s in shapes if isinstance(s, (Text, Button))]
    assert "100%" in texts_ and "0 s" in texts_ and "Stop" in texts_ and "Show on game" in texts_
    assert [(s.text, s.detail) for s in shapes if isinstance(s, Button) and s.detail] == [("▸ On", "on"), ("Off", "off"), ("Show on game", "on")]


def test_hiding_everything_closes_the_window_and_show_or_settings_bring_it_all_back():
    """Criterion 11. Since the new overlay layout, the hidden dock has no Settings button."""
    one = plugin("One", [[("Go", "go")]], [Box(1, 2, 3, 4)])
    for hide in ("Hide all drawings", "toolbar"):
        screen = Display([one])
        screen.press("Settings", SMALL)
        if hide == "toolbar":
            next(s for s in screen.now(picture=SMALL) if isinstance(s, Button) and s.text == "Hide").press()
        else:
            screen.press(hide, SMALL)
        assert [s.text for s in screen.now(picture=SMALL) if isinstance(s, Button)] == ["", "Show"]  # the mark, and Show
        screen.press("Show", SMALL)
        shapes = screen.now(picture=SMALL)
        assert DRAWN_BOX in shapes and "Go" in [getattr(s, "text", "") for s in shapes] and screen.window(SMALL) is None
    screen.press("Hide", SMALL)
    assert "Settings" not in [s.text for s in screen.now(picture=SMALL) if isinstance(s, Button)]  # hidden: the mark and Show only


def test_remotely_the_last_button_closes_the_overlay_after_a_second_click_and_sends_nothing(monkeypatch):
    """Criterion 12, the screen's remote half."""
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen = Display([plugin("One", [])], targets=RemoteTargets())
    screen.press("Close overlay", SMALL)
    assert not screen.shut_down
    now[0] += 1
    screen.press("Click again to close", SMALL)
    assert screen.shut_down and screen.sent == []


def test_each_button_asks_for_its_own_place_locally(tmp_path):
    """Criterion 14, locally, with the real local targets and a recording opener."""
    import leafpeek
    from leafpeek.desktop import Target
    from leafpeek.engine.inputs import PushInput
    host = leafpeek.Host(PushInput(), tmp_path / "data", settings_folder=tmp_path / "settings", local=True)
    screen = Display(host.view()["plugins"], capture=lambda: None, targets=LocalTargets(host))
    screen.press("Settings", SMALL)
    name = host.view()["plugins"][0]["name"]
    win = screen.window(SMALL)
    for b in buttons(win):
        if b.text in ("Configure", "Open logs", "Report issue", "View screenshots"):
            b.press()
    configure = [t for t in screen.opened if t.kind == "edit"]
    assert [t.where for t in configure] == [str(tmp_path / "settings" / "plugins" / f"{name}.yaml"), str(tmp_path / "settings" / "core.yaml")]
    assert [t for t in screen.opened if t.kind != "edit"] == [Target("folder", str(tmp_path / "data" / "logs")), Target("web", ISSUES),
                                                               Target("folder", str(tmp_path / "data" / "recordings"), make=True),
                                                               Target("folder", str(tmp_path / "data" / "logs")), Target("web", ISSUES)]


def test_remotely_only_the_web_address_is_opened_and_the_rest_say_where_things_are(monkeypatch):
    """Criterion 14, remotely: the sentences go to the window's notice, and no message holds a path."""
    from leafpeek.desktop import Target
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen = Display([plugin("One", [])], targets=RemoteTargets())
    screen.press("Settings", SMALL)
    win = screen.window(SMALL)
    pressed = []
    for b in buttons(win):
        if b.text in ("Configure", "Open logs", "Report issue"):
            b.press()
            pressed.append(" ".join(s.text for s in screen.window(SMALL).contents if isinstance(s, Text) and s.colour == window.RED))
    assert screen.opened == [Target("web", ISSUES), Target("web", ISSUES)]
    assert pressed == ["The settings are on the computer that runs LeafPeek's core.", "The logs are on the computer that runs LeafPeek's core.",
                       "The logs are on the computer that runs LeafPeek's core.", "The settings are on the computer that runs LeafPeek's core.",
                       "The logs are on the computer that runs LeafPeek's core.", "The logs are on the computer that runs LeafPeek's core."]
    assert not any("/" in json.dumps(m) for m in screen.sent)


def test_a_report_shows_in_the_window_and_as_a_notice_with_its_seconds_left_for_ten_seconds(monkeypatch):
    """The notice rule (plan decision 5): reported from any thread through the queue, taken out of it when the screen draws. Since
    the new overlay layout it is also a notice, with an "i" and its seconds left, while the window is open too."""
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen = Display([plugin("One", [])])
    screen._reports.put(("open stopped with code 1", "info"))
    screen.press("Settings", SMALL)
    in_window = lambda: [s.text for s in screen.window(SMALL).contents if isinstance(s, Text) and s.colour == window.RED]  # noqa: E731
    notices = lambda: [s.text for s in screen.now(picture=SMALL) if isinstance(s, Text)]  # noqa: E731
    assert in_window() == ["open stopped with code 1"] and notices() == ["i", "open stopped with code 1", "10 s"]
    screen.press("Settings", SMALL)
    now[0] += 4.5
    assert notices() == ["i", "open stopped with code 1", "6 s"]
    now[0] += 5.6
    assert notices() == []
    screen.press("Hide", SMALL)
    screen._reports.put(("while hidden", "info"))
    screen.now(picture=SMALL)
    assert screen._reports.empty()  # taken out while hidden, so reports never pile up


def test_the_opener_s_report_reaches_the_notice_through_the_queue(monkeypatch):
    """The `report` the opener is given is the queue's `put`, so it may be called from the opener's waiting thread."""
    import threading
    screen = Display([plugin("One", [])])
    screen._opener = lambda target, report: threading.Thread(target=report, args=("The file /x does not exist.",)).start()
    screen.press("Report issue", SMALL)
    end = time.monotonic() + 10
    while "The file /x does not exist." not in [s.text for s in screen.window(SMALL).contents if isinstance(s, Text)]:
        assert time.monotonic() < end


# Open web UI (work item 2026-12-22-the-overlay-s-settings-window-has-a-button-that-opens-the-web-page; its criteria)

@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("capture", [False, True])
def test_open_web_ui_stands_on_a_line_that_was_free_and_moves_nothing(scale, capture):
    """Criterion 1."""
    without, dialog = (drawn(SettingsWindow(), plugins(7), scale, capture=capture, page=page) for page in (False, True))
    new = button(dialog, "Open web UI")
    assert inside(dialog) and dialog.height == without.height
    places = [[(b.text, b.x, b.y, b.width, b.height) for b in buttons(d) if b.text != "Open web UI"] for d in (without, dialog)]
    assert places[0] == places[1] and len(buttons(dialog)) == len(buttons(without)) + 1
    for other in dialog.contents:
        if other is not new and not isinstance(other, Line):
            right, bottom = right_and_bottom(other)
            assert right <= new.x or new.x + new.width <= other.x or bottom <= new.y or new.y + new.height <= other.y, other


def test_open_web_ui_opens_the_page_once_and_is_not_there_without_an_address():
    """Criteria 2 and 3."""
    from leafpeek.desktop import Target
    host = type("Host", (), {})()
    screen = Display([plugin("One", [])], targets=LocalTargets(host, "http://127.0.0.1:8770"))
    screen.press("Settings", SMALL)
    button(screen.window(SMALL), "Open web UI").press()
    assert screen.opened == [Target("web", "http://127.0.0.1:8770")] and screen.sent == []
    for targets in (LocalTargets(host), RemoteTargets()):
        screen = Display([plugin("One", [])], targets=targets)
        screen.press("Settings", SMALL)
        assert "Open web UI" not in [b.text for b in buttons(screen.window(SMALL))]
