"""LeafPeek's own controls on the web page (leafpeek/host/own_controls.py): what a page may ask, who may ask it, and what the program
then does. The opener is always a stand-in, so that no test opens a place on the real computer."""

from __future__ import annotations

import json
import logging
import threading

import pytest

import leafpeek
import waiting
from leafpeek.engine.inputs import PushInput
from leafpeek.host import own_controls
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
                    "report": ISSUES, "captures_in": None, "capture": None, "told": [], "stopping": False}
    json.dumps(seen)


def test_the_view_for_another_computer_offers_nothing_and_holds_no_path(controls, opener, tmp_path):
    """Criterion 5, its own half."""
    controls.ask(OPEN_LOG, True)
    controls.step()
    opener.reports[0](f"{tmp_path} does not exist")
    seen = controls.view(False)
    assert seen == {"here": False, "can": [], "started_with": "leafpeek run", "version": leafpeek.__version__, "report": ISSUES,
                    "captures_in": None, "capture": None, "told": [], "stopping": False}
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
