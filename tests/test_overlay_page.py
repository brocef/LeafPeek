"""`leafpeek overlay --page`: what the overlay shows for a page in the player's browser, and how it starts and ends. The numbers of the criteria are those
of the spec of "The overlay beside the web app on the same computer".

Nothing real is opened: the window and the canvas are made up, no browser is started, and the clock is one that the test moves. Who may connect is
in tests/test_page_link.py."""

from __future__ import annotations

import argparse
import json
import os
import re
import socket
import subprocess
import sys
import threading
from dataclasses import replace
from types import SimpleNamespace

import pytest

import leafpeek
from fakes import FakeClock, FakeGame, fake_platform
from leafpeek import desktop, platform
from leafpeek.engine.inputs import PushInput
from leafpeek.host import page_link
from leafpeek.host.page_link import CODE_LASTS, HERE, Code, Keys, written
from leafpeek.host.screen import Screen
from leafpeek.host.targets import ISSUES, PageTargets
from leafpeek.overlay import Box, Button, Dialog
from leafpeek.tools import overlay
from leafpeek.tools.overlay import FromPage, JoinFile
from test_host import flat
from test_overlay import Measuring
from test_overlay_command import MARK, OneWindow, dock, view, words
from test_placing import RETINA

PAGE = "https://example.org"
SOON = 10  # seconds; only a failing test takes that long
FINISH = "Finish in your browser: press Connect the overlay."
START = "Share the game on example.org to start."
ANEW = START + " If the page does not know this overlay, start it with --join."
SILENT = "The page in your browser says nothing. Is its tab still open?"
TOO_OLD = "This overlay is too old for the site. The page in your browser, under Overlay, shows the command that updates it."
TOO_NEW = "This overlay is newer than the site. Load the page again."
UNSAVED = "The overlay could not save the page's key, so they are not joined. Its log says why."
DEAF = "This overlay cannot be reached any more. Close it and start it again."
UNOPENED = "Your browser could not be opened. Open the address that stands where you started the overlay."
NOTICES = {FINISH, START, ANEW, SILENT, TOO_OLD, TOO_NEW, UNSAVED, DEAF, UNOPENED}
modes = pytest.mark.skipif(os.name == "nt", reason="Windows has no such modes: the file lies in the player's own folder")


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    """The LeafPeek folder of a test."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    return tmp_path / "leafpeek"


class FakeLink:
    """Stands in for the connection: `said` plays what it tells, and `sent` holds what the overlay sends."""

    address = PAGE

    def __init__(self):
        self.sent = []

    def send(self, message):
        self.sent.append(message)


class Playing:
    """The overlay for a page, drawn one step at a time."""

    def __init__(self, code=False):
        self.canvas, self.clock, self.link, self.opened = Measuring(), FakeClock(), FakeLink(), []
        self.code = Code(self.clock()) if code else None
        made = replace(fake_platform(FakeGame()), windows=OneWindow(RETINA, 2.0), overlay=lambda: self.canvas)
        self.overlay = FromPage(self.link, self.code, made, self.clock, lambda target, report: self.opened.append(target))

    def hears(self, *told):
        for what in told:
            self.overlay.heard(*(what if isinstance(what, tuple) else (what, None)))
        return self

    def draws(self, after=0.0):
        """What is drawn `after` seconds later."""
        self.clock.now += after
        self.overlay.overlay.step(self.clock.now)
        return self.canvas.shown[1]

    def press(self, text):
        next(s for s in flat(self.draws()) if isinstance(s, Button) and s.text == text).press()


VIEW = ("view", view())


def notice(shapes):
    """The one notice of ours, with the dock and nothing on the game. A long one can be drawn over several lines or cut, so its start counts."""
    text = words(shapes)
    assert "Settings" in text and MARK not in text and "some EXP" not in text and not any(isinstance(s, Box) for s in shapes)
    found = [known for known in NOTICES if known in text]
    longest = max(found, key=len) if found else None
    assert longest is not None and all(known in longest for known in found), text
    return longest


def drawn(shapes):
    text = words(shapes)
    assert not [known for known in NOTICES if known in text]
    return MARK in text and "some EXP" in text


# what is drawn


def test_views_are_drawn_where_the_shared_window_is():
    playing = Playing().hears("joined", VIEW)
    assert drawn(playing.draws()) and playing.canvas.shown[0].screen == RETINA.frame


def test_a_share_that_is_not_the_game_s_window_is_told_as_ever():
    playing = Playing().hears("joined", ("view", view(share="monitor")))
    assert "Share the game's window, not the whole screen." in words(playing.draws()) and MARK not in words(playing.draws())


def test_drawings_go_at_the_next_drawing_after_the_connection_ends():
    """Criterion 9."""
    playing = Playing().hears("joined", VIEW)
    assert drawn(playing.draws())
    before = dock(playing.draws())
    assert notice(playing.hears("gone").draws()) == SILENT and playing.canvas.shown[0] == RETINA
    assert dock(playing.draws(after=3600)) and before and notice(playing.draws()) == SILENT


def test_drawings_go_when_a_page_says_nothing_for_five_seconds_and_come_back_with_its_next_word():
    """Criterion 9. A hanging reader's page is silent, though its connection stays."""
    playing = Playing().hears("joined", VIEW)
    assert drawn(playing.draws(after=5))
    assert notice(playing.draws(after=0.1)) == SILENT
    assert drawn(playing.hears("same").draws())
    for _ in range(5):
        assert drawn(playing.hears("same").draws(after=4))
    assert notice(playing.draws(after=1.1)) == SILENT
    assert drawn(playing.hears(VIEW).draws())


def test_a_page_that_shares_nothing_may_be_silent_for_any_time_and_be_closed():
    """Criterion 9."""
    playing = Playing().hears("joined")
    assert notice(playing.draws()) == START and notice(playing.draws(after=3600)) == START
    assert drawn(playing.hears(VIEW).draws())
    assert notice(playing.hears("nothing").draws()) == START and notice(playing.draws(after=3600)) == START
    assert notice(playing.hears("gone").draws(after=60)) == START


def test_same_counts_only_for_a_view_of_the_page_that_says_it():
    playing = Playing().hears("joined", VIEW, "joined", "same")
    assert notice(playing.draws()) == START
    playing.hears(VIEW, "gone", "same")
    assert notice(playing.draws()) == SILENT


def test_same_after_nothing_brings_no_old_view_back():
    """It says then only that the page is still there. A new view draws again."""
    playing = Playing().hears("joined", VIEW)
    assert drawn(playing.draws())
    assert notice(playing.hears("nothing", "same").draws()) == START and notice(playing.hears("same").draws(after=3600)) == START
    assert drawn(playing.hears(VIEW).draws())


@pytest.mark.parametrize("before", [(), ("joined",), ("joined", VIEW, "gone"), ("page too old",)], ids=["no page", "nothing shared", "gone", "another number"])
def test_an_overlay_that_nobody_can_reach_any_more_says_so(before):
    assert notice(Playing(code=True).hears(*before, "deaf").draws()) == DEAF


def test_the_page_that_is_there_still_draws_when_no_other_can_come():
    playing = Playing().hears("joined", VIEW, "deaf")
    assert drawn(playing.draws())
    assert notice(playing.hears("gone").draws()) == DEAF


def test_before_any_page_comes_the_notice_names_join():
    """Criterion 19."""
    playing = Playing()
    assert notice(playing.draws()) == ANEW and notice(playing.draws(after=3600)) == ANEW


def test_a_code_s_notice_stays_until_it_is_used_or_too_old():
    playing = Playing(code=True)
    assert notice(playing.draws()) == FINISH and notice(playing.draws(after=CODE_LASTS - 1)) == FINISH
    assert notice(playing.draws(after=1)) == ANEW
    playing = Playing(code=True)
    playing.code.used = True
    assert notice(playing.hears("joined").draws()) == START


def test_a_page_that_joined_earlier_draws_while_a_code_waits():
    playing = Playing(code=True).hears("joined")
    assert notice(playing.draws()) == FINISH
    assert drawn(playing.hears(VIEW).draws())


@pytest.mark.parametrize("told, says", [("overlay too old", TOO_OLD), ("page too old", TOO_NEW), ("not saved", UNSAVED)])
def test_what_kept_a_page_from_joining_is_said_until_one_joins(told, says):
    """Criterion 16."""
    playing = Playing(code=True).hears(told)
    assert notice(playing.draws()) == says and notice(playing.draws(after=60)) == says
    assert drawn(playing.hears("joined", VIEW).draws())


def test_without_a_view_nothing_is_left_of_what_the_last_one_said():
    """The settings window still lists the plugins; their problems and the host's notices are of the past."""
    last = {**view(), "notices": [{"text": "the host's notice", "tone": "bad"}], "text_size": None, "before_play": True}
    last["plugins"][0]["problem"] = "it stopped"
    playing = Playing().hears("joined", ("view", last))
    assert [s.text for s in playing.draws() if isinstance(s, Button)] == ["", "Show"]
    playing.press("Show")
    assert "the host's notice" in words(playing.draws()) and "it stopped" in words(playing.draws())
    playing.hears("gone")
    playing.link.sent.clear()
    assert notice(playing.draws()) == SILENT and "the host's notice" not in words(playing.draws()) and "it stopped" not in words(playing.draws())
    playing.draws(after=30)
    assert playing.link.sent == []  # the text size is not said to nobody, again and again
    playing.press("Settings")
    window = next(s for s in playing.draws() if isinstance(s, Dialog))
    assert "Tracker" in words(window.contents)


def test_a_page_that_went_silent_before_play_leaves_the_whole_dock():
    """The game may have gone on since. Nobody pressed Show, which would open the dock by itself."""
    playing = Playing().hears("joined", ("view", {**view(), "before_play": True}))
    small = ["", "Show"]
    assert [s.text for s in playing.draws() if isinstance(s, Button)] == small
    assert notice(playing.draws(after=5.1)) == SILENT
    assert {"Hide", "Settings"} <= {s.text for s in playing.draws() if isinstance(s, Button)}
    assert notice(playing.hears("gone").draws()) == SILENT


def test_the_text_size_is_said_to_each_page_that_does_not_know_it():
    unknown = ("view", {**view(), "text_size": None})
    playing = Playing().hears("joined", unknown)
    playing.draws()
    playing.hears("gone", "joined", unknown).draws(after=2)
    assert playing.link.sent == [{"type": "text_size", "size": 1.0}] * 2


@pytest.mark.parametrize("wrong", [{"scale": 1}, {"scale": "wide", "plugins": []}, {"scale": 1, "plugins": [{}]}, {"scale": 1, "plugins": 7, "picture": [1, 2], "share": {"surface": "monitor"}}], ids=repr)
def test_a_wrong_view_is_told_and_does_not_spoil_what_comes_after(wrong):
    playing = Playing().hears("joined", ("view", wrong))
    assert "Error" in words(playing.draws())
    assert notice(playing.hears("gone").draws()) == SILENT
    assert drawn(playing.hears("joined", VIEW).draws())


def test_a_wrong_view_s_own_words_are_not_logged(caplog):
    playing = Playing()
    for number in range(3):
        wrong = view()
        wrong["plugins"][0]["title"] = [f"words of the page {number}"]
        playing.hears("joined", ("view", wrong))
        assert "Error" in words(playing.draws())
    assert "words of the page" not in caplog.text
    line, = [record.getMessage() for record in caplog.records if "shapes could not be made" in record.getMessage()]  # once, though the words differ
    assert re.search(r"TypeError at .*\w+\.py:\d+$", line)


def test_a_view_s_short_title_is_as_short_as_a_plugin_s_own():
    long = view()
    long["plugins"][0]["short_title"] = "x" * 5000
    said = words(Playing().hears("joined", ("view", long)).draws())
    assert "x" * 16 in said and "x" * 17 not in said


def test_an_empty_view_draws_nothing_and_does_not_spoil_what_comes_after():
    playing = Playing().hears("joined", ("view", {}))
    assert playing.draws() == []
    assert notice(playing.hears("gone").draws()) == SILENT


def test_a_view_without_what_the_overlay_does_not_draw_looks_the_same(tmp_path):
    """Criterion 8: the page leaves these out (`less.ts` of the web library)."""
    host = leafpeek.Host(PushInput(), tmp_path / "data")
    whole = {**json.loads(json.dumps(host.view())), "picture": [2732, 1592], "scale": 2, "share": {"surface": "window"}}
    whole["plugins"].append(view()["plugins"][0] | {"data": {"a": 1}, "settings": {"b": 2}, "web_panel": None})
    less = {key: value for key, value in whole.items() if key not in ("values", "declarations", "settings", "unsaved")}
    less["plugins"] = [{key: value for key, value in plugin.items() if key not in ("data", "settings", "web_panel")} for plugin in whole["plugins"]]
    assert len(less) == len(whole) - 4 and all(len(a) == len(b) - 3 for a, b in zip(less["plugins"], whole["plugins"], strict=True))

    def shapes(given, opened):
        screen = Screen(lambda message: None, None, targets=PageTargets())
        if opened:
            next(s for s in screen.shapes(given) if isinstance(s, Button) and s.text == "Settings").press()
        plain = [replace(s, action=print, drag=None) if isinstance(s, Button) else s for s in flat(screen.shapes(given))]
        return [s for s in plain if type(s).__name__ != "ScrollArea"]

    for opened in (False, True):
        assert shapes(less, opened) == shapes(whole, opened) and MARK in words(shapes(less, opened))


def test_configure_and_open_logs_say_where_these_are_on_the_page():
    """Criterion 12."""
    playing = Playing().hears("joined", VIEW)
    playing.press("Settings")
    assert not {"Capture", "View screenshots", "Open web UI"} & {s.text for s in flat(playing.draws()) if isinstance(s, Button)}
    playing.press("Configure")
    assert "The settings are on LeafPeek's page in your browser, under Settings." in words(flat(playing.draws()))
    playing.press("Open logs")
    assert "LeafPeek's log is on its page in your browser: Save the log." in words(flat(playing.draws()))
    targets = PageTargets()
    assert targets.where("report", "core") == desktop.Target("web", ISSUES) and not targets.local
    assert all(isinstance(targets.where(what, "core"), str) for what in ("configure", "logs", "screenshots", "page"))


# the file that leads the browser on


def test_the_file_leads_on_to_the_address_and_only_the_player_can_read_it(folder):
    """Criterion 21."""
    file = JoinFile(folder)
    code = Code(0)
    leads_on = file.write(code.address(PAGE))
    assert leads_on == (folder / "overlay-join.html").as_uri() and written(code.secret) not in leads_on
    text = (folder / "overlay-join.html").read_text(encoding="utf-8")
    assert f'<script>location.replace("{code.address(PAGE)}")</script>' in text and '<meta name="referrer" content="no-referrer">' in text
    assert [one.name for one in folder.iterdir()] == ["overlay-join.html"]
    if os.name != "nt":
        assert (folder / "overlay-join.html").stat().st_mode & 0o777 == 0o600
    file.drop()
    assert list(folder.iterdir()) == []


def test_nothing_in_an_address_can_end_the_script(folder):
    JoinFile(folder).write('https://example.org/"</script><script>alert(1)//')
    assert (folder / "overlay-join.html").read_text(encoding="utf-8").count("</script>") == 1


def test_a_file_that_is_held_for_a_moment_is_deleted_later(folder, monkeypatch):
    file = JoinFile(folder)
    file.write(PAGE)

    def held(*_, **__):
        raise PermissionError("another program reads it")

    with monkeypatch.context() as reading:
        reading.setattr(overlay.Path, "unlink", held)
        file.drop()
    assert (folder / "overlay-join.html").exists()
    file.drop()
    assert not (folder / "overlay-join.html").exists()


# the whole command


class Steps(Measuring):
    """A canvas on which a test does one thing after each drawing. After the last, the overlay is closed."""

    def __init__(self, *steps):
        super().__init__()
        self.steps, self.made = list(steps), None

    def wait(self, seconds):
        if self.steps:
            step = self.steps[0]
            if step(self) is not again:
                self.steps.pop(0)
        else:
            self.made._screen.shut_down = True


again = object()  # what a step gives that waits for something: it is done once more after the next drawing


class Command:
    """`leafpeek overlay` with these words, on a made-up platform and with a browser that only remembers."""

    def __init__(self, monkeypatch, capsys):
        self.clock, self.opened, self.capsys = FakeClock(), [], capsys
        self.canvas = Steps()
        monkeypatch.setattr(platform, "current", lambda system=None: replace(fake_platform(FakeGame()), windows=OneWindow(RETINA, 2.0), overlay=lambda: self.canvas))
        monkeypatch.setattr(platform, "opener", lambda system=None: self)
        monkeypatch.setattr(platform, "stop_requests", lambda: self)  # the real ones would change what Ctrl+C does to the tests
        # The command's one clock. Its module's `time` is replaced by a stand-in, so that nothing else's time stands still.
        monkeypatch.setattr(overlay, "time", SimpleNamespace(monotonic=self.clock))
        making = FromPage.__init__

        def remembered(made, link, code=None, **given):
            making(made, link, code, **given)
            self.canvas.made, self.made, self.link, self.code = made, made, link, code

        monkeypatch.setattr(FromPage, "__init__", remembered)

    def open(self, kind, where, start):
        """As a system's opener."""
        self.opened.append((kind, where))
        return None

    def handle(self, handler):
        """As a system's stop requests."""
        self.ask_to_stop = handler

    def ignore(self):
        self.ask_to_stop = None

    def __call__(self, *words, steps=()):
        self.canvas.steps = list(steps)
        parser = argparse.ArgumentParser()
        overlay.COMMAND[2](parser)
        code = overlay.COMMAND[3](parser.parse_args(words))
        self.said = self.capsys.readouterr()
        return code


@pytest.fixture
def command(monkeypatch, capsys):
    return Command(monkeypatch, capsys)


@pytest.fixture
def network():
    """For the tests that open a port. The package is in the extras `mac` and `windows`."""
    pytest.importorskip("websockets", reason="the package websockets (the extras mac and windows of pyproject.toml) is not installed")


def refused(command):
    lines = command.said.err.splitlines()
    assert len(lines) == 1 and command.said.out == "" and command.opened == []
    return lines[0]


@pytest.mark.parametrize("given", ["http://example.com", "example.org", "https://", "", "http://example.com/#/overlay/a-code"])
def test_an_address_that_is_no_page_s_is_refused_in_one_line(command, given):
    """Criterion 12."""
    assert command("--page", given) == 1
    assert "https://" in refused(command) and "a-code" not in command.said.err


def test_join_without_a_page_and_a_port_that_is_none_are_refused_in_one_line(command):
    assert command("--join") == 1 and "--page" in refused(command)
    assert command("--page", PAGE, "--port", "70000") == 1 and "65535" in refused(command)


def test_a_second_overlay_and_a_port_of_another_program_end_in_one_line(command, network, folder):
    """Criterion 11. On Windows this tries `platform.bind_alone`."""
    with socket.create_server((HERE, 0)) as other:
        port = other.getsockname()[1]
        assert command("--page", PAGE, "--port", str(port)) == 1
    taken = f"Port {port} is taken: LeafPeek's overlay already runs, or another program uses it."
    assert refused(command) == taken
    first = page_link.PageLink(PAGE, Keys(folder), 0)
    try:
        (folder / "overlay-join.html").parent.mkdir(parents=True, exist_ok=True)
        (folder / "overlay-join.html").write_text("the first overlay's", encoding="utf-8")
        assert command("--page", PAGE, "--port", str(first.port)) == 1
        assert refused(command) == taken.replace(str(port), str(first.port))
        assert (folder / "overlay-join.html").exists()  # it is not the second one's to delete
    finally:
        first.close()


def hide_the_package(monkeypatch):
    """As where `websockets` is not installed, also when a test before this one has loaded it."""
    for name in {"websockets", *(name for name in sys.modules if name.startswith("websockets."))}:
        monkeypatch.setitem(sys.modules, name, None)


def test_without_the_package_it_says_what_is_missing(command, monkeypatch):
    hide_the_package(monkeypatch)
    assert command("--page", PAGE, "--port", "0") == 1 and "needs the Python package websockets" in refused(command)


def test_without_a_page_it_does_what_it_did_and_needs_no_package(command, monkeypatch):
    """Criterion 17."""
    hide_the_package(monkeypatch)
    monkeypatch.setattr(sys, "stdin", iter([json.dumps(view())]))
    assert command() == 0 and command.said.err == ""
    asked = "import sys, leafpeek.cli, leafpeek.tools.overlay, leafpeek.host.page_link, leafpeek.host.in_browser\nleafpeek.cli.build_parser()\nprint([m for m in sys.modules if m.startswith('websockets')])"
    assert subprocess.run([sys.executable, "-c", asked], capture_output=True, encoding="utf-8", timeout=60, check=True).stdout.strip() == "[]"


def test_a_first_joining_by_the_address_that_was_opened(command, network, folder):
    """The whole way, with a page's end of the test's own: the file's address is opened, the page joins with the code in it, its view is drawn, a click
    arrives, and at the end the page hears that the overlay goes."""
    from test_page_link import Page

    seen, file = SimpleNamespace(), folder / "overlay-join.html"

    def joins(canvas):
        seen.first = notice(canvas.shown[1])
        address = json.loads(re.search(r"location\.replace\((.*)\)", file.read_text(encoding="utf-8"))[1])
        assert address.startswith(f"{PAGE}/#/overlay/")
        seen.code = address.rpartition("/")[2]
        seen.page = Page(command.link, page_link.base64.urlsafe_b64decode(seen.code + "="), "code").join()

    def shows(canvas):
        seen.file_after_joining = file.exists()
        seen.page.say({"type": "view", "view": view()})

    def clicks(canvas):
        if MARK not in words(canvas.shown[1]):
            return again
        next(s for s in canvas.shown[1] if isinstance(s, Button) and s.text == "Settings").press()
        return None

    def stops(canvas):
        next(s for s in flat(canvas.shown[1]) if isinstance(s, Button) and s.text == "Stop").press()

    def listens(canvas):
        seen.heard = []
        seen.reading = threading.Thread(target=lambda: seen.heard.extend(seen.page.last_words()), daemon=True)
        seen.reading.start()

    assert command("--page", f"{PAGE}/some/page", "--port", "0", steps=[joins, shows, clicks, stops, listens]) == 0
    seen.reading.join(SOON)
    assert seen.first == FINISH and not seen.file_after_joining
    assert command.opened == [("web", file.as_uri())]
    assert command.said.out.splitlines()[-1] == f"{PAGE}/#/overlay/{seen.code}" and command.said.err == ""
    assert [message["message"] for message in seen.heard] == [{"type": "text_size", "size": 1.0}, {"type": "setting", "owner": "Tracker", "name": "started", "value": False},
                                                              {"type": "text_size", "size": None}]
    log = (folder / "logs" / "overlay.log").read_text(encoding="utf-8")
    key = json.loads((folder / "overlay-page.json").read_text(encoding="utf-8"))[PAGE]
    assert "the page has joined" in log and seen.code not in log and key not in log
    # The next start: the overlay knows the page, so it makes no code and opens nothing.
    command.opened.clear()
    assert command("--page", PAGE, "--port", "0", steps=[lambda canvas: setattr(seen, "second", notice(canvas.shown[1]))]) == 0
    assert command.opened == [] and seen.second == ANEW and command.code is None and "#" not in command.said.out
    # And with --join a new one, while the key stays as it is until somebody joins.
    assert command("--page", PAGE, "--port", "0", "--join", steps=[lambda canvas: setattr(seen, "third", notice(canvas.shown[1]))]) == 0
    assert len(command.opened) == 1 and seen.third == FINISH and written(command.code.secret) != seen.code
    assert json.loads((folder / "overlay-page.json").read_text(encoding="utf-8")) == {PAGE: key} and not file.exists()


def test_the_file_goes_after_ten_minutes_and_an_old_one_at_the_start(command, network, folder):
    """Criterion 21."""
    folder.mkdir(parents=True)
    Keys(folder).put(PAGE, written(bytes(32)))
    for left in ("overlay-join.html", ".overlay-join.html.0123.tmp"):
        (folder / left).write_text("of an overlay that was stopped by force", encoding="utf-8")
    there = lambda: sorted(one.name for one in folder.iterdir() if "join" in one.name)  # noqa: E731
    seen = []
    assert command("--page", PAGE, "--port", "0", steps=[lambda canvas: seen.append(there())]) == 0
    assert seen == [[]]

    def later(seconds):
        def step(canvas):
            seen.append(there())
            command.clock.now += seconds
        return step

    seen.clear()
    assert command("--page", PAGE, "--port", "0", "--join", steps=[later(CODE_LASTS - 1), later(1), later(0)]) == 0
    assert seen == [["overlay-join.html"], ["overlay-join.html"], []]


@pytest.mark.parametrize("how", ["the system", "the file"])
def test_a_browser_that_cannot_be_opened_is_told_and_no_code_is_written_down(command, network, folder, monkeypatch, how):
    """Criterion 21."""
    def fails(*_):
        raise OSError(13, "it is not allowed")

    if how == "the system":
        monkeypatch.setattr(command, "open", lambda kind, where, start: (command.opened.append((kind, where)), fails()))
    else:
        monkeypatch.setattr(page_link, "write_private", fails)
    seen = []
    assert command("--page", PAGE, "--port", "0", steps=[lambda canvas: seen.append(canvas.shown[1])]) == 0
    code = written(command.code.secret)
    assert notice(seen[0]) == UNOPENED and code not in repr(seen[0])
    log = (folder / "logs" / "overlay.log").read_text(encoding="utf-8")
    assert "it is not allowed" in log and code not in log and code not in str(command.opened) and code not in command.said.err
    assert command.said.out.endswith(f"{PAGE}/#/overlay/{code}\n")  # so the player can still open it


def test_the_port_and_the_file_are_given_back_when_no_overlay_can_be_drawn(command, network, folder, monkeypatch):
    made = []
    taking = page_link.PageLink.__init__
    monkeypatch.setattr(page_link.PageLink, "__init__", lambda link, *given, **named: (made.append(link), taking(link, *given, **named))[1])
    monkeypatch.setattr(platform, "current", lambda system=None: fake_platform(FakeGame()))  # has no overlay
    assert command("--page", PAGE, "--port", "0") == 1 and "not supported on this system yet" in refused(command)
    with pytest.raises(ConnectionRefusedError):
        socket.create_connection((HERE, made[0].port), timeout=SOON)
    assert not (folder / "overlay-join.html").exists()


# The command in a program of its own, on a made-up system: no window is looked for, and no browser opens. It says when it has drawn.
APART = f"""
import sys
sys.path.insert(0, {os.path.dirname(__file__)!r})  # before the folder it is started in, which has a conftest of its own
import threading
from dataclasses import replace
from types import SimpleNamespace
from fakes import FakeGame, fake_platform
from leafpeek import cli, platform
from test_overlay import Measuring

class Canvas(Measuring):
    def wait(self, seconds):
        print("drawn", flush=True)
        threading.Event().wait(seconds)

made = replace(fake_platform(FakeGame()), overlay=Canvas)
platform.current = lambda system=None: made
platform.opener = lambda system=None: SimpleNamespace(open=lambda kind, where, start: None)
sys.exit(cli.main(["overlay", "--page", "https://example.org", "--port", "0"]))
"""


def test_a_request_to_stop_ends_it_cleanly(network, folder):
    """Ctrl+Break on Windows, SIGTERM elsewhere: the file with the unused code goes, and the log has its last line."""
    program = platform.processes().start([sys.executable, "-c", APART], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         stoppable=True)
    try:
        said = []
        for line in program.stdout:
            said.append(line.decode().strip())
            if said[-1] == "drawn":
                break
        assert said[-1] == "drawn", said
        assert (folder / "overlay-join.html").exists()
        reading = threading.Thread(target=program.stdout.read, daemon=True)  # so that it never waits for room to write
        reading.start()
        program.ask_to_stop()
        assert program.wait(SOON) == 0
        reading.join(SOON)
    finally:
        program.end_all()
        program.wait(SOON)
    assert not (folder / "overlay-join.html").exists()
    assert (folder / "logs" / "overlay.log").read_text(encoding="utf-8").splitlines()[-1].endswith("LeafPeek's overlay ended")
