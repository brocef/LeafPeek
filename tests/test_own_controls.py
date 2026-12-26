"""LeafPeek's own controls on the web page (leafpeek/host/own_controls.py): what a page may ask, who may ask it, and what the program
then does. The opener is always a stand-in, so that no test opens a place on the real computer."""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path

import pytest

import leafpeek
import waiting
from conftest import make_frame
from leafpeek.engine.inputs import PushInput
from leafpeek.frames import keeping, recording
from leafpeek.frames.clips import Clips
from leafpeek.host import logs, own_controls
from leafpeek.host.own_controls import OwnControls
from leafpeek.host.targets import ISSUES, LocalTargets

OPEN_LOG = {"type": "control", "do": "open", "what": "logs", "owner": "core"}
SHUT_DOWN = {"type": "control", "do": "shut_down"}
EACH = [OPEN_LOG, {"type": "control", "do": "open", "what": "configure", "owner": "debugger"}, SHUT_DOWN]
WRONG = [
    {"type": "control"}, {"type": "control", "do": "dance"}, {"type": "control", "do": None}, {"type": "control", "do": ["open"]},
    {"type": "control", "do": {}}, {**SHUT_DOWN, "now": True}, {**OPEN_LOG, "path": "/etc/passwd"},
    {"type": "control", "do": "open", "what": "logs"}, {"type": "control", "do": "open", "owner": "core"},
    {**OPEN_LOG, "what": "report"}, {**OPEN_LOG, "what": "secrets"}, {**OPEN_LOG, "what": ["logs"]}, {**OPEN_LOG, "what": None},
    {**OPEN_LOG, "owner": 3}, {**OPEN_LOG, "owner": None}, {**OPEN_LOG, "owner": ["core"]}, {**OPEN_LOG, "owner": True},
]


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Opener:
    """Stands in for `desktop.open`: keeps what it was given, and how to report."""

    def __init__(self):
        self.opened, self.reports = [], []

    def __call__(self, target, report):
        self.opened.append(target)
        self.reports.append(report)


@pytest.fixture
def host(tmp_path):
    return leafpeek.Host(PushInput(), tmp_path / "data", settings_folder=tmp_path / "settings", local=True)


@pytest.fixture
def opener():
    return Opener()


@pytest.fixture
def controls(host, opener):
    made = OwnControls("leafpeek run", Clock())
    made.attach(host, LocalTargets(host), opener=opener)
    return made


CAPTURE = {"type": "control", "do": "capture", "delay": 0}
CANCEL = {"type": "control", "do": "cancel_capture"}


class FakeClips:
    """Counts the captures asked of it. `captured` says what the last one did and when it was asked for, as `Clips` does."""

    def __init__(self):
        self.captured, self.notes, self.asked = ("", -1.0), [], 0

    def capture(self, note):
        self.notes.append(note)
        self.tells("saved capture-x")

    def tells(self, text):
        """What a capture does that is asked for now, the overlay's button's too."""
        self.asked += 1
        self.captured = (text, float(self.asked))

    def ends(self, text):
        """What came of the capture that was being written, asked for when it began."""
        self.captured = (text, self.captured[1])


@pytest.fixture
def clips():
    return FakeClips()


@pytest.fixture
def capturing(host, opener, clips):
    made = OwnControls("leafpeek run", Clock())
    made.attach(host, LocalTargets(host), clips, opener)
    return made


def refused(controls, message, here=True):
    with pytest.raises(ValueError) as reason:
        controls.ask(message, here)
    return str(reason.value)


def nothing_done(controls, opener):
    controls.step()
    return opener.opened == [] and not controls.stopping


@pytest.mark.parametrize("message", WRONG, ids=json.dumps)
def test_a_wrong_shape_is_refused_and_nothing_is_done(controls, opener, message):
    """Criterion 3."""
    assert refused(controls, message) == "Not a message LeafPeek understands."
    assert nothing_done(controls, opener)


@pytest.mark.parametrize("what", ["logs", "configure"])
@pytest.mark.parametrize("owner", ["x", "../../../other", "", "..", "Core", "core.yaml"])
def test_an_owner_the_host_does_not_have_is_refused_before_any_lookup(controls, host, opener, tmp_path, monkeypatch, what, owner):
    """Criterion 3 and the review's finding 1: joined into the logs folder's path, `../../../other` names a real file here."""
    (tmp_path / "data" / "logs" / "plugins").mkdir(parents=True)
    (tmp_path / "other.log").write_text("not LeafPeek's", encoding="utf-8")
    monkeypatch.setattr(LocalTargets, "where", lambda *_: pytest.fail("a place was looked up"))
    assert refused(controls, {**OPEN_LOG, "what": what, "owner": owner}) == f"There is no plugin {owner!r}."
    assert nothing_done(controls, opener)


@pytest.mark.parametrize("message", [*EACH, *WRONG[:3], {**OPEN_LOG, "owner": "x"}], ids=json.dumps)
def test_another_computer_is_refused_before_the_message_is_looked_at(controls, opener, message):
    """Criterion 2, its own half."""
    assert refused(controls, message, here=False) == "Only a page on the computer that runs LeafPeek can do this."
    assert nothing_done(controls, opener)


@pytest.mark.parametrize("what, owner", [("logs", "core"), ("logs", "debugger"), ("configure", "core"), ("configure", "debugger")])
def test_open_gives_the_opener_the_place_at_the_next_step_and_once(controls, host, opener, what, owner):
    """Criterion 6."""
    message = {**OPEN_LOG, "what": what, "owner": owner}
    controls.ask(message, True)
    controls.ask(dict(message), True)
    assert opener.opened == []
    controls.step()
    assert opener.opened == [LocalTargets(host).where(what, owner)]
    controls.step()
    assert len(opener.opened) == 1
    controls.ask(message, True)  # asked again later: opened again
    controls.step()
    assert len(opener.opened) == 2


def test_a_failure_the_opener_reports_is_told_for_ten_seconds(controls, opener):
    """Criterion 7. The opener reports from a thread of its own."""
    controls.ask(OPEN_LOG, True)
    controls.step()
    reporting = threading.Thread(target=opener.reports[0], args=("the log could not be opened",))
    reporting.start()
    waiting.held(reporting, 10, "the report was given")
    assert controls.view(True)["told"] == [{"text": "the log could not be opened", "tone": "warning"}]
    controls._clock.now += 9.9
    assert len(controls.view(True)["told"]) == 1
    controls._clock.now += 0.2
    assert controls.view(True)["told"] == []


def test_an_error_while_opening_is_told_and_never_ends_the_program(controls, host, caplog):
    def fails(target, report):
        raise RuntimeError("no such thing")

    controls.attach(host, LocalTargets(host), opener=fails)
    controls.ask(OPEN_LOG, True)
    controls.ask({**OPEN_LOG, "what": "configure"}, True)
    controls.step()
    assert [t["tone"] for t in controls.view(True)["told"]] == ["warning"]
    assert "no such thing" in caplog.text


def test_shutting_down_stops_everything_else_being_taken(controls, opener):
    """Criterion 11 and the review's finding 4: also a message for the host, which would be lost."""
    passed = []
    controls.pass_on(passed.append, {"type": "turn"})
    assert not controls.stopping and controls.view(True)["stopping"] is False
    controls.ask(SHUT_DOWN, True)
    assert controls.stopping and controls.view(True)["stopping"] is True and controls.view(False)["stopping"] is True
    for message in [*EACH, WRONG[0]]:
        assert refused(controls, message) == "LeafPeek is shutting down."
    with pytest.raises(ValueError, match="LeafPeek is shutting down."):
        controls.pass_on(passed.append, {"type": "turn"})
    assert passed == [{"type": "turn"}]


def test_the_program_itself_can_say_that_it_is_ending(controls):
    controls.stop()
    assert controls.stopping and controls.view(True)["stopping"] is True


def test_no_message_is_taken_after_stopping_is_set(controls):
    """The check and the passing on are one: while a message is being passed on, `stop` waits, so the host has it before it stops."""
    passing, go, order = threading.Event(), threading.Event(), []

    def send(message):
        passing.set()
        waiting.held(go, 10, "the test let the message through")
        order.append("sent")

    first = threading.Thread(target=controls.pass_on, args=(send, {"type": "turn"}))
    first.start()
    waiting.held(passing, 10, "the message was being passed on")
    second = threading.Thread(target=lambda: (controls.stop(), order.append("stopped")))
    second.start()
    assert not controls.stopping
    go.set()
    waiting.held(first, 10, "the message was passed on")
    waiting.held(second, 10, "stopping was set")
    assert order == ["sent", "stopped"] and controls.stopping


def test_each_request_taken_is_one_line_in_the_log(controls, caplog):
    """Criterion 12. A refused one is no line."""
    caplog.set_level(logging.INFO, "leafpeek")
    refused(controls, WRONG[0])
    refused(controls, OPEN_LOG, here=False)
    assert caplog.messages == []
    controls.ask(OPEN_LOG, True)
    controls.ask({**OPEN_LOG, "what": "configure", "owner": "debugger"}, True)
    controls.ask(SHUT_DOWN, True)
    assert caplog.messages == ["asked on the web page: open the log of core", "asked on the web page: open the settings file of debugger",
                               "asked on the web page: shut down"]


def test_the_view_says_what_can_be_done_here(controls):
    seen = controls.view(True)
    assert seen == {"here": True, "can": ["configure", "logs", "shut_down"], "started_with": "leafpeek run", "version": leafpeek.__version__,
                    "report": ISSUES, "captures_in": None, "capture": None, "wait": None, "told": [], "stopping": False}
    json.dumps(seen)


def test_the_view_for_another_computer_offers_nothing_and_holds_no_path(controls, opener, tmp_path):
    """Criterion 5, its own half."""
    controls.ask(OPEN_LOG, True)
    controls.step()
    opener.reports[0](f"{tmp_path} does not exist")
    seen = controls.view(False)
    assert seen == {"here": False, "can": [], "started_with": "leafpeek run", "version": leafpeek.__version__, "report": ISSUES,
                    "captures_in": None, "capture": None, "wait": None, "told": [], "stopping": False}
    assert str(tmp_path) not in json.dumps(seen)


def test_before_it_is_attached_it_offers_nothing():
    bare = OwnControls("leafpeek run", Clock())
    assert bare.view(True)["can"] == []
    for message in EACH:
        assert refused(bare, message) == "This LeafPeek cannot do that."
    bare.step()


def test_without_captures_screenshots_are_not_offered(controls, opener):
    message = {"type": "control", "do": "open", "what": "screenshots", "owner": "core"}
    assert refused(controls, message) == "This LeafPeek cannot do that."
    assert refused(controls, {**message, "owner": "debugger"}) == "Not a message LeafPeek understands."
    assert nothing_done(controls, opener)


def test_the_opener_is_looked_up_when_it_is_needed(host, monkeypatch):
    """By default `desktop.open`, as `Screen` takes it, so that a test can put a stand-in there."""
    stand_in = Opener()
    monkeypatch.setattr(own_controls.desktop, "open", stand_in)
    made = OwnControls("leafpeek run", Clock())
    made.attach(host, LocalTargets(host))
    made.ask(OPEN_LOG, True)
    made.step()
    assert len(stand_in.opened) == 1


# Capture (step 2).

def test_with_captures_the_view_offers_them_and_names_their_folder(capturing, host):
    seen = capturing.view(True)
    assert seen["can"] == ["capture", "screenshots", "configure", "logs", "shut_down"]
    assert seen["captures_in"] == logs.shown(host.folder / "recordings") and seen["capture"] is None
    elsewhere = capturing.view(False)
    assert elsewhere["can"] == [] and elsewhere["captures_in"] is None and elsewhere["capture"] is None


def test_the_captures_folder_is_named_from_the_home_folder(capturing, monkeypatch, tmp_path):
    """The page never shows the name of the person's home folder."""
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert capturing.view(True)["captures_in"] == str(Path("~/data/recordings"))


@pytest.mark.parametrize("delay", [-1, 31, 1.5, 5.0, True, False, "5", None, [5]], ids=repr)
def test_a_wrong_delay_is_refused(capturing, clips, delay):
    """Criterion 3."""
    assert refused(capturing, {**CAPTURE, "delay": delay}) == "Not a message LeafPeek understands."
    capturing.step()
    assert clips.notes == [] and capturing.view(True)["capture"] is None


@pytest.mark.parametrize("message", [{"type": "control", "do": "capture"}, {**CAPTURE, "to": "/tmp"}, {**CANCEL, "delay": 0}], ids=json.dumps)
def test_a_capture_with_a_missing_or_an_extra_key_is_refused(capturing, clips, message):
    assert refused(capturing, message) == "Not a message LeafPeek understands."
    capturing.step()
    assert clips.notes == []


def test_the_view_tells_the_wait_last_asked_for_and_the_most(capturing):
    """The core has no setting for it any more, and the overlay's own wait is not the page's: the field begins with the last one asked for."""
    assert capturing.view(True)["wait"] == {"last": 0, "most": 30} and capturing.view(False)["wait"] is None
    capturing.ask({**CAPTURE, "delay": 5}, True)
    capturing.ask(CANCEL, True)
    refused(capturing, {**CAPTURE, "delay": 31})
    assert capturing.view(True)["wait"] == {"last": 5, "most": 30}


def test_another_computer_cannot_capture(capturing, clips):
    for message in (CAPTURE, CANCEL):
        assert refused(capturing, message, here=False) == own_controls.ELSEWHERE
    capturing.step()
    assert clips.notes == []


def test_without_captures_none_is_offered(controls):
    for message in (CAPTURE, CANCEL):
        assert refused(controls, message) == "This LeafPeek cannot do that."


def test_with_no_delay_it_captures_at_the_next_step_with_a_note_of_its_own(capturing, clips):
    """Criterion 8, and the review's finding 9."""
    capturing.ask(CAPTURE, True)
    assert clips.notes == [] and capturing.view(True)["capture"] == {"state": "saving", "text": "saving the picture"}
    assert refused(capturing, CAPTURE) == "A capture is already under way."
    capturing.step()
    capturing.step()
    assert clips.notes == [keeping.PAGE_CAPTURE_NOTE]
    assert capturing.view(True)["capture"] == {"state": "saved", "text": "saved capture-x"}


def test_a_delay_is_counted_down_and_then_one_capture_is_taken(capturing, clips):
    """Criterion 8."""
    capturing.ask({**CAPTURE, "delay": 5}, True)
    seen = []
    for _ in range(5):
        capturing.step()
        seen.append(capturing.view(True)["capture"])
        capturing._clock.now += 0.99
    assert seen == [{"state": "counting", "left": left} for left in (5, 5, 4, 3, 2)] and clips.notes == []
    assert refused(capturing, {**CAPTURE, "delay": 0}) == "A capture is already under way."
    assert capturing.view(False)["capture"] is None
    capturing._clock.now = 1004.99
    capturing.step()
    assert clips.notes == [] and capturing.view(True)["capture"] == {"state": "counting", "left": 1}
    capturing._clock.now = 1005.0
    capturing.step()
    capturing.step()
    assert len(clips.notes) == 1


def test_a_waiting_capture_can_be_cancelled(capturing, clips):
    """Criterion 8."""
    assert refused(capturing, CANCEL) == "No capture is waiting."
    capturing.ask({**CAPTURE, "delay": 5}, True)
    capturing.ask(CANCEL, True)
    assert capturing.view(True)["capture"] is None
    capturing._clock.now += 60
    capturing.step()
    assert clips.notes == [] and refused(capturing, CANCEL) == "No capture is waiting."
    capturing.ask(CAPTURE, True)  # another can be asked for at once
    capturing.step()
    assert len(clips.notes) == 1


def test_a_capture_being_written_refuses_another(capturing, clips):
    clips.captured = ("saving capture-x", 1.0)  # also one from the overlay's button
    assert capturing.view(True)["capture"] == {"state": "saving", "text": "saving capture-x"}
    assert refused(capturing, CAPTURE) == "A capture is already under way."


SAVED = {"state": "saved", "text": "saved capture-x"}
FAILED = {"state": "failed", "text": own_controls.NOT_CAPTURED}


def shown(controls):
    return controls.view(True)["capture"]


@pytest.fixture
def broken(clips, monkeypatch):
    """Makes the next captures raise, first telling `text` as `Clips` does when it fails after naming the capture."""
    def breaks(text=None):
        def fails(note):
            if text is not None:
                clips.tells(text)
            raise RuntimeError("no memory")

        monkeypatch.setattr(clips, "capture", fails)

    return breaks


def test_a_cancelled_capture_does_not_bring_back_what_an_earlier_one_did(capturing, clips):
    """Review round 1, finding 1: after Cancel capture the card said "saved", of the capture before."""
    capturing.ask(CAPTURE, True)
    capturing.step()
    assert shown(capturing) == SAVED
    capturing.ask({**CAPTURE, "delay": 5}, True)
    assert shown(capturing)["state"] == "counting"
    capturing.ask(CANCEL, True)
    assert shown(capturing) is None
    capturing.step()
    assert shown(capturing) is None
    clips.tells("saving capture-o")  # one from the overlay's button, later
    assert shown(capturing) == {"state": "saving", "text": "saving capture-o"}
    clips.ends("saved capture-o")
    assert shown(capturing) == {"state": "saved", "text": "saved capture-o"}


def test_the_overlay_s_capture_taken_during_a_cancelled_wait_shows(capturing, clips):
    capturing.ask({**CAPTURE, "delay": 5}, True)
    clips.tells("saving capture-o")
    assert shown(capturing) == {"state": "counting", "left": 5}
    capturing.ask(CANCEL, True)
    assert shown(capturing) == {"state": "saving", "text": "saving capture-o"}
    clips.ends("saved capture-o")
    assert shown(capturing) == {"state": "saved", "text": "saved capture-o"}


def test_a_refused_capture_hides_nothing(capturing, clips):
    clips.tells("saving capture-o")
    refused(capturing, CAPTURE)
    clips.ends("saved capture-o")
    refused(capturing, {**CAPTURE, "delay": 31})
    assert shown(capturing) == {"state": "saved", "text": "saved capture-o"}


@pytest.mark.parametrize("text", [None, "saving capture-y"], ids=["before it was named", "after it was named"])
def test_an_error_while_capturing_shows_as_failed_and_another_can_be_asked_for(capturing, clips, broken, monkeypatch, text):
    """Review round 1, finding 1: not what the capture before it did, and not "saving" for ever."""
    capturing.ask(CAPTURE, True)
    capturing.step()
    broken(text)
    capturing.ask(CAPTURE, True)
    capturing.step()
    capturing.step()
    assert shown(capturing) == FAILED and capturing.view(True)["told"] == []
    capturing.ask({**CAPTURE, "delay": 5}, True)
    assert shown(capturing)["state"] == "counting"
    capturing.ask(CANCEL, True)
    assert shown(capturing) is None  # nor the failure of the one before
    monkeypatch.undo()
    capturing.ask(CAPTURE, True)
    capturing.step()
    assert shown(capturing) == SAVED


def test_the_overlay_s_capture_after_an_error_shows(capturing, clips, broken):
    broken()
    capturing.ask(CAPTURE, True)
    capturing.step()
    assert shown(capturing) == FAILED
    clips.tells("saved capture-o")
    assert shown(capturing) == {"state": "saved", "text": "saved capture-o"}


def test_an_error_is_still_shown_once_an_overlay_capture_asked_for_before_it_is_written(capturing, clips, broken):
    broken()
    capturing.ask({**CAPTURE, "delay": 5}, True)
    clips.tells("saving capture-o")
    capturing._clock.now += 5
    capturing.step()
    clips.ends("saved capture-o")
    assert shown(capturing) == FAILED


def test_no_waiting_capture_is_taken_once_leafpeek_is_ending(capturing, clips):
    capturing.ask({**CAPTURE, "delay": 5}, True)
    capturing.ask(SHUT_DOWN, True)
    assert capturing.view(True)["capture"] is None
    capturing._clock.now += 60
    capturing.step()
    assert clips.notes == []


def test_the_captures_folder_is_opened(capturing, host, opener):
    """Criterion 6, `screenshots`."""
    capturing.ask({"type": "control", "do": "open", "what": "screenshots", "owner": "core"}, True)
    capturing.step()
    assert opener.opened == [LocalTargets(host).where("screenshots", "core")]


def test_captures_are_lines_in_the_log(capturing, caplog):
    """Criterion 12."""
    caplog.set_level(logging.INFO, "leafpeek")
    capturing.ask({**CAPTURE, "delay": 5}, True)
    capturing.ask(CANCEL, True)
    capturing.ask(CAPTURE, True)
    assert caplog.messages == ["asked on the web page: capture in 5 seconds", "asked on the web page: cancel the capture",
                               "asked on the web page: capture"]


def test_a_real_capture_is_saved_where_the_page_says(tmp_path, monkeypatch):
    """Criterion 9: with a real `Clips`, whose pictures here are made by the test and not taken from the screen."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    host = leafpeek.Host(PushInput(), tmp_path / "data", local=True)
    source = PushInput()
    clips = Clips(source)
    made = OwnControls("leafpeek run", Clock())
    made.attach(host, LocalTargets(host), clips, Opener())
    made.ask(CAPTURE, True)
    made.step()
    assert made.view(True)["capture"] == {"state": "failed", "text": "there is no picture of the game to save"}
    source.submit(make_frame().pixels)
    clips.next(threading.Event())
    writing, go, real = threading.Event(), threading.Event(), recording.RecordingWriter.frame

    def frame(self, picture):
        writing.set()
        waiting.held(go, 10, "the test let the picture be written")
        return real(self, picture)

    monkeypatch.setattr(recording.RecordingWriter, "frame", frame)
    made.ask(CAPTURE, True)
    made.step()
    waiting.held(writing, 10, "the capture was being written")
    assert made.view(True)["capture"]["state"] == "saving"
    go.set()
    for thread in clips._capturing:
        waiting.held(thread, 10, "the capture was written")
    seen = made.view(True)
    assert seen["capture"]["state"] == "saved"
    (saved,) = keeping.counted_captures(tmp_path / "data" / "recordings")
    assert seen["capture"]["text"] == f"saved {saved}" and seen["captures_in"] == logs.shown(tmp_path / "data" / "recordings")
