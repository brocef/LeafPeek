"""The font set a run starts with (design section 9): the setting, or the computer the pictures come from."""

from __future__ import annotations

import io
import json
import logging
import threading

import pytest
import yaml

import leafpeek
from fakes import FakeGame, fake_platform
from leafpeek.engine import inputs
from leafpeek.engine.glyphs import choose_set
from leafpeek.engine.inputs import LocalCapture, PushInput, Replay
from leafpeek.frames import recording
from leafpeek.frames.recording import RecordingWriter
from leafpeek.host.host import font_set_of
from leafpeek.tools import doctor, following
from leafpeek.tools.events import events_of_recording
from leafpeek.tools.read import read_recording
from test_font_sets import overlay, templates  # noqa: F401 (a fixture)
from test_status_bar import frame_with


@pytest.mark.parametrize("setting, pictures_from, chosen", [
    ("auto", "mac", "crossover"), ("auto", "windows", "windows"), ("auto", None, "crossover"),
    ("crossover", "windows", "crossover"), ("windows", "mac", "windows"), ("windows", None, "windows"),
    (None, "windows", "windows"), ("whisky", "windows", "windows"),
])
def test_the_set_is_the_settings_or_the_computers(setting, pictures_from, chosen):
    assert choose_set(setting, pictures_from) == chosen


@pytest.mark.parametrize("computer, chosen", [("mac", "crossover"), ("windows", "windows"), (None, "crossover")])
def test_the_game_captured_here_is_read_with_this_computers_letters(monkeypatch, computer, chosen):
    monkeypatch.setattr(inputs, "here", lambda: computer)
    assert leafpeek.Engine(frames=LocalCapture(fake_platform(FakeGame()))).font_set() == chosen
    assert leafpeek.Engine(frames=LocalCapture(fake_platform(FakeGame())), font_set="crossover").font_set() == "crossover"
    assert leafpeek.Engine(frames=LocalCapture(fake_platform(FakeGame())), font_set="windows").font_set() == "windows"


def made_on(path, computer, *names):
    """A recording whose header says it was made on `computer` (as `platform.system_name()` would)."""
    real = recording.platform.system_name
    recording.platform.system_name = lambda system=None: computer
    try:
        with RecordingWriter(path, start=0.0) as writer:
            for i, name in enumerate(names):
                writer.frame(frame_with(name, at=0.25 * i))
    finally:
        recording.platform.system_name = real
    return path


@pytest.mark.parametrize("computer, expected", [("mac", "mac"), ("windows", "windows"), ("linux", None)])
def test_a_replay_says_the_computer_its_recording_was_made_on(tmp_path, computer, expected):
    replay = Replay(made_on(tmp_path / "rec", computer, "level-41"))
    assert replay.pictures_from is None  # not known before it is opened
    replay.open()
    assert replay.pictures_from == expected
    assert leafpeek.Engine(frames=replay).font_set() == choose_set("auto", expected)


def test_a_replay_without_a_platform_in_its_header_is_not_known(tmp_path):
    path = made_on(tmp_path / "rec", "windows", "level-41")
    entries = path / recording.ENTRIES_FILE
    lines = entries.read_text(encoding="utf-8").split("\n")
    header = json.loads(lines[0])
    del header["platform"]
    entries.write_text("\n".join([json.dumps(header), *lines[1:]]), encoding="utf-8", newline="\n")
    replay = Replay(path)
    replay.open()
    assert replay.pictures_from is None


def test_pushed_and_shared_pictures_start_with_the_shared_letters(tmp_path):
    assert leafpeek.Engine(frames=PushInput()).font_set() == "crossover"
    assert leafpeek.Engine(frames=PushInput(), browser=True).font_set() == "crossover"
    assert leafpeek.Host(PushInput(), tmp_path, browser=True).engine.font_set() == "crossover"


@pytest.fixture
def without_d(templates):  # noqa: F811
    """A windows overlay without the d, so that Bandit is read with the shared letters and not with Windows'."""
    overlay(templates, "names", {"left_out": ["d"]})


@pytest.mark.parametrize("computer, job", [("mac", "Bandit"), ("windows", None)])
def test_the_engine_reads_a_recording_with_its_computers_letters(tmp_path, without_d, computer, job):
    engine = leafpeek.Engine(frames=Replay(made_on(tmp_path / "rec", computer, "level-41")))
    engine.start()
    assert engine.wait(10)
    engine.stop()
    seen = engine.state.snapshot().get("job")
    assert (seen.value if seen else None) == job


@pytest.mark.parametrize("font_set, job", [("auto", "unknown"), ("crossover", "Bandit"), ("windows", "unknown")])
def test_read_follows_the_recordings_computer_unless_told(tmp_path, without_d, font_set, job):
    out = io.StringIO()
    assert read_recording(made_on(tmp_path / "rec", "windows", "level-41"), out, font_set) == 0
    assert out.getvalue().rstrip().endswith(f"job {job}")


@pytest.mark.parametrize("font_set, job", [("auto", "Bandit"), ("windows", "unknown")])
def test_read_of_a_mac_recording(tmp_path, without_d, font_set, job):
    out = io.StringIO()
    read_recording(made_on(tmp_path / "rec", "mac", "level-41"), out, font_set)
    assert out.getvalue().rstrip().endswith(f"job {job}")


@pytest.mark.parametrize("font_set, has_job", [("auto", False), ("crossover", True)])
def test_events_follow_the_recordings_computer(tmp_path, without_d, font_set, has_job):
    out = io.StringIO()
    assert events_of_recording(made_on(tmp_path / "rec", "windows", "level-41"), out, font_set) == 0
    assert ("job Bandit" in out.getvalue()) == has_job


@pytest.mark.parametrize("value, chosen, problems", [("auto", "auto", 0), ("windows", "windows", 0), ("crossover", "crossover", 0),
                                                     ("Windows", "auto", 1), (3, "auto", 1)])
def test_the_setting_is_checked(value, chosen, problems):
    assert font_set_of(value)[0] == chosen and len(font_set_of(value)[1]) == problems


@pytest.mark.parametrize("value, chosen", [("windows", "windows"), ("crossover", "crossover"), ("nonsense", "crossover")])
def test_the_host_reads_with_the_setting(tmp_path, caplog, value, chosen):
    (tmp_path / "settings").mkdir()
    (tmp_path / "settings" / "core.yaml").write_text(yaml.safe_dump({"font_set": value}), encoding="utf-8", newline="\n")
    with caplog.at_level(logging.WARNING, "leafpeek"):
        host = leafpeek.Host(PushInput(), tmp_path)
    assert host.engine.font_set() == chosen
    assert ("font_set must be" in caplog.text) == (value == "nonsense")
    assert leafpeek.Host(PushInput(), tmp_path / "other", font_set="windows").engine.font_set() == "windows"  # --font-set


def test_the_setting_is_declared_with_auto():
    core = yaml.safe_load((leafpeek.host.host.Path(leafpeek.host.host.__file__).parent / "settings.yaml").read_text(encoding="utf-8"))
    assert core["font_set"]["default"] == "auto" and core["font_set"]["type"] == "text"


def test_the_commands_take_a_font_set(monkeypatch, tmp_path):
    parser = following.argparse.ArgumentParser()
    following.add_arguments(parser)
    assert parser.parse_args([]).font_set is None and parser.parse_args(["--font-set", "windows"]).font_set == "windows"
    with pytest.raises(SystemExit):
        parser.parse_args(["--font-set", "whisky"])
    assert following.font_set_setting("crossover") == "crossover"
    monkeypatch.setattr(following.data, "leafpeek_folder", lambda: tmp_path)
    assert following.font_set_setting(None) == "auto"  # no settings file
    (tmp_path / "settings").mkdir()
    (tmp_path / "settings" / "core.yaml").write_text("font_set: windows\n", encoding="utf-8", newline="\n")
    assert following.font_set_setting(None) == "windows"
    (tmp_path / "settings" / "core.yaml").write_text("font_set: whisky\n", encoding="utf-8", newline="\n")
    assert following.font_set_setting(None) == "auto"


@pytest.mark.parametrize("computer, font_set, line", [
    ("windows", "auto", "font set: windows (the letters of this computer)"),
    ("mac", "auto", "font set: crossover (the letters of this computer)"),
    ("windows", "crossover", "font set: crossover (forced)"),
])
def test_doctor_says_the_font_set(monkeypatch, computer, font_set, line):
    monkeypatch.setattr(doctor, "here", lambda: computer)
    out = io.StringIO()
    doctor.doctor(fake_platform(FakeGame()), out=out, font_set=font_set)
    assert line in out.getvalue().splitlines()


# Pictures handed over: the program says which computer they come from (`PushInput.pictures_from`).

@pytest.mark.parametrize("computer", ["mac", "windows", None])
def test_a_program_can_say_which_computer_its_pictures_come_from(computer):
    assert PushInput().pictures_from is None and PushInput(pictures_from=computer).pictures_from == computer
    frames = PushInput(pictures_from="windows")
    frames.pictures_from = computer
    assert frames.pictures_from == computer


@pytest.mark.parametrize("wrong", ["linux", "Windows", "", 1, True, ["mac"]])
def test_a_computer_leafpeek_does_not_know_is_refused_and_changes_nothing(wrong):
    with pytest.raises(ValueError, match="pictures_from"):
        PushInput(pictures_from=wrong)
    frames = PushInput(pictures_from="windows")
    with pytest.raises(ValueError, match="pictures_from"):
        frames.pictures_from = wrong
    assert frames.pictures_from == "windows"


@pytest.mark.parametrize("setting, read", [("auto", True), ("crossover", False)])
def test_pictures_handed_over_are_read_with_the_letters_of_the_computer_named(setting, read):
    from test_browser_share import gain_picture

    frames, stopped = PushInput(), threading.Event()
    engine = leafpeek.Engine(frames=frames, browser=True, font_set=setting)

    def lines():
        frames.submit(gain_picture())
        engine.process(frames.next(stopped))
        return [line and line.amount for line in engine.state.snapshot()["gain_lines"].value]

    assert 18 not in lines()
    frames.pictures_from = "windows"
    assert (18 in lines()) == read


# A source built on `PushInput` may name its computer in its class.

def test_a_class_that_names_its_computer_is_read_with_its_letters_and_can_be_told_another():
    from test_browser_share import gain_picture

    class FromWindows(PushInput):
        pictures_from = "windows"

    frames = FromWindows()
    engine = leafpeek.Engine(frames=frames, browser=True, font_set="auto")
    frames.submit(gain_picture())
    engine.process(frames.next(threading.Event()))
    assert 18 in [line and line.amount for line in engine.state.snapshot()["gain_lines"].value]

    assert FromWindows(pictures_from="mac").pictures_from == "mac"
    with pytest.raises(ValueError, match="pictures_from"):
        frames.pictures_from = "linux"
    assert frames.pictures_from == "windows"
    frames.pictures_from = None
    assert frames.pictures_from is None
    assert FromWindows().pictures_from == "windows" and PushInput().pictures_from is None  # each object has its own


def test_a_computer_named_by_a_class_beside_or_above_is_kept_and_a_wrong_one_is_refused():
    class Windows:
        pictures_from = "windows"

    class Beside(Windows, PushInput):
        pass

    class Below(Beside):
        pass

    class Own(PushInput):
        @property
        def pictures_from(self):
            return "mac"

    assert Beside().pictures_from == Below().pictures_from == "windows" and Own().pictures_from == "mac"
    with pytest.raises(ValueError, match="pictures_from"):
        type("Wrong", (PushInput,), {"pictures_from": "linux"})
