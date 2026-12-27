"""The host with settings files: made at start, followed while running, and changed from displays (the configuration item's spec)."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pytest
import yaml

import leafpeek
import waiting
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.glyphs import CHOICES
from leafpeek.host import plugins as bridge
from leafpeek.host import settings
from leafpeek.host.driven import DrivenHost

FOLDER = Path(__file__).parent / "plugins"
BUNDLED = ("debugger", "progression_tracker", "market_analyzer", "party_quester")


def declared(name):
    """A bundled plugin's own settings and their defaults, read from its plugin.yaml, so that this cannot drift; {} when it declares none."""
    manifest = yaml.safe_load((Path(leafpeek.__file__).parent / "plugins" / name / "plugin.yaml").read_text(encoding="utf-8"))
    return {setting: given["default"] for setting, given in (manifest.get("settings") or {}).items()}


BIG = 10**400  # a whole number of 401 digits: too large for a float, but well under Python's 4300-digit limit for reading one
SETTINGS = {"rows_shown": 7, "scale": 1.5, "enabled": True, "greeting": "hello", "lookback_days": 7, "show_deals": True}


def make(tmp_path, *names, **given):
    more = tmp_path / "more"
    more.mkdir(parents=True, exist_ok=True)
    for name in names:
        if not (more / name).exists():
            shutil.copytree(FOLDER / name, more / name)
    return leafpeek.Host(PushInput(), tmp_path / "player", [more], **given)


def until(true, seconds=10.0):
    waiting.until(true, seconds, "the host's view, or a file it writes, did not reach the state waited for (the host signals no"
                  " event a test could wait on instead)")


def taken(host, tmp_path, owner):
    """Waits until the host has taken in `owner`'s settings file as it is now on disk: two looks agreed on it
    (settings.SettingsFile.check). Nothing signals that, so it is polled."""
    now = settings_file(tmp_path, owner).read_bytes()  # as written: on Windows, write_text writes each line end as \r\n
    waiting.until(lambda: host._files[owner]._known == now, 10, f"the host took in the new {owner} settings file")


def entry(host, name):
    return next(p for p in host.view()["plugins"] if p["name"] == name)


def rows(host, name):
    return [piece["text"] for part in entry(host, name)["panel"] if part["type"] == "row" for piece in part["pieces"] if "text" in piece]


def row(host, name, start):
    return next((text[len(start):] for text in rows(host, name) if text.startswith(start)), None)


def settings_file(tmp_path, owner):
    return tmp_path / "player/settings" / ("core.yaml" if owner == "core" else f"plugins/{owner}.yaml")


def on_disk(tmp_path, owner):
    return yaml.safe_load(settings_file(tmp_path, owner).read_text(encoding="utf-8"))


def write(tmp_path, owner, text):
    path = settings_file(tmp_path, owner)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def running():
    started = []

    def start(host):
        started.append(host)
        host.start()
        return host

    yield start
    for host in started:
        host.stop()


def test_files_are_made_with_the_defaults(tmp_path):
    """Criterion 2."""
    make(tmp_path, local=True)
    assert on_disk(tmp_path, "core") == {"data_folder": "", "font_set": "auto", "record_moments": True, "debug_pictures": True,
                                         "log_file_kb": 1024, "log_files_kept": 3, "screenshots_kept": 1000, "debug_pictures_kept": 100}
    for name in BUNDLED:
        assert on_disk(tmp_path, name) == {"started": name != "debugger", **declared(name)}
    for owner in ("core", *BUNDLED):
        lines = settings_file(tmp_path, owner).read_text(encoding="utf-8").splitlines()
        for at, line in enumerate(lines):
            if line and not line.startswith("#"):
                assert lines[at - 1].startswith("# ") and "default:" in lines[at - 1]
    lines = settings_file(tmp_path, "core").read_text(encoding="utf-8").splitlines()
    comment = lines[lines.index("data_folder: ''") - 1]
    assert "On Windows, write it with / between folders." in comment and "double quotes" not in comment
    for name, value in (("log_file_kb", 1024), ("log_files_kept", 3)):  # the logs item's two settings
        assert "applies when LeafPeek next starts" in lines[lines.index(f"{name}: {value}") - 1]


def test_the_screenshot_limit_s_two_settings(tmp_path):
    """The screenshot limit's criterion 13: in core.yaml with their comments, limits enforced, local only."""
    make(tmp_path, local=True)
    lines = settings_file(tmp_path, "core").read_text(encoding="utf-8").splitlines()
    for name, value, keep in (("screenshots_kept", 1000, "Give one a category to keep it."),
                              ("debug_pictures_kept", 100, "Move one into a folder inside debug to keep it.")):
        comment = lines[lines.index(f"{name}: {value}") - 1]
        assert keep in comment and "the oldest are deleted, at most 10 at a time" in comment
        assert "In a synced data folder, deletions reach every copy." in comment and f"default: {value}" in comment
    for name, bad, default, limits in (("screenshots_kept", 0, 1000, "from 1 to 100000"), ("screenshots_kept", 100001, 1000, "from 1 to 100000"),
                                       ("debug_pictures_kept", 0, 100, "from 1 to 10000"), ("debug_pictures_kept", 10001, 100, "from 1 to 10000")):
        folder = tmp_path / f"{name}-{bad}"
        folder.mkdir()
        write(folder, "core", f"{name}: {bad}\n")
        view = make(folder, local=True).view()
        assert view["settings"][name] == default
        assert f"{name} must be a whole number {limits}, not {bad}; using {default}" in view["notice"]
    (tmp_path / "server").mkdir()
    assert "screenshots_kept" not in make(tmp_path / "server").view()["settings"]


def test_a_host_that_is_not_local_has_no_local_settings(tmp_path):
    """Criterion 19, the first half."""
    host = make(tmp_path)
    assert on_disk(tmp_path, "core") == {"font_set": "auto"} == host.view()["settings"]
    for message in ({"type": "setting", "owner": "core", "name": "data_folder", "value": "/tmp"}, {"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 2}):
        with pytest.raises(ValueError):
            host.send(message)


def test_declared_settings_reach_the_plugin_in_order_and_wrong_ones_are_left_out(tmp_path, running, caplog):
    """Criterion 1."""
    host = running(make(tmp_path, "settings", "wrong_settings"))
    assert list(on_disk(tmp_path, "settings")) == ["started", *SETTINGS]
    until(lambda: row(host, "settings", "hello ") == json.dumps(SETTINGS))
    until(lambda: row(host, "wrong_settings", "hello ") == json.dumps({"good": True}))
    assert on_disk(tmp_path, "wrong_settings") == {"started": True, "good": True}
    refused = [r.getMessage() for r in caplog.records if r.getMessage().startswith("wrong_settings: the setting")]
    assert len(refused) == 10
    for name in ("no_default", "no_description", "outside", "chosen", "later", "on, yes or true", "off, no or false", "started", "Shown", "2x"):
        assert any(f"the setting {name} is left out" in text for text in refused), name


def test_a_missing_setting_is_added_and_started_false_is_kept(tmp_path):
    """Criterion 3, through the host."""
    write(tmp_path, "progression_tracker", "started: false\n")  # a plugin that is on by default
    host = make(tmp_path)
    assert on_disk(tmp_path, "progression_tracker") == {"started": False, **declared("progression_tracker")}
    assert not entry(host, "progression_tracker")["on"] and entry(host, "progression_tracker")["started"] is False


# As LeafPeek wrote the Debugger's file while it was on by default. It wrote `started: true` at the first start, so that such a file
# does not say whether the player chose it.
BEFORE = """# Settings of Debugger. LeafPeek made this file with the defaults.
# Change a value and save; LeafPeek notices within 3 seconds. A value it cannot use is replaced by its default,
# and LeafPeek says so. LeafPeek writes this file again when a setting is changed from the overlay or the web
# page, so comments of your own are not kept. Delete the file to go back to the defaults.

# Whether LeafPeek starts this plugin. (true or false; default: true)
started: {}
"""


@pytest.mark.parametrize("made", [
    lambda folder: leafpeek.Host(PushInput(), folder, local=True), lambda folder: leafpeek.Host(PushInput(), folder),
    lambda folder: DrivenHost(PushInput(most_waiting=1), folder, browser=True)], ids=["leafpeek run", "a host of one's own", "a browser's page"])
def test_the_debugger_is_off_until_the_player_turns_it_on(tmp_path, made):
    host = made(tmp_path)
    assert {p["name"]: p["on"] for p in host.view()["plugins"]} == {"debugger": False, "market_analyzer": True, "party_quester": True, "progression_tracker": True}


def test_the_debugger_stays_on_once_it_was_turned_on(tmp_path):
    host = make(tmp_path)
    assert not entry(host, "debugger")["on"]
    host.send({"type": "turn", "plugin": "debugger", "on": True})
    host.stop()  # handles what was sent
    assert on_disk(tmp_path, "debugger")["started"] is True and entry(make(tmp_path), "debugger")["on"]


NOW = BEFORE.replace("default: true", "default: false")


def text_of(tmp_path, owner):
    return settings_file(tmp_path, owner).read_bytes().decode("utf-8")  # with its line ends


@pytest.mark.parametrize("on", ["true", "false"])
def test_a_file_from_before_the_debugger_was_off_at_first_turns_it_off_once(tmp_path, on):
    write(tmp_path, "debugger", BEFORE.format(on))
    write(tmp_path, "market_analyzer", "started: true\n")
    host = make(tmp_path)
    assert {p["name"]: p["on"] for p in host.view()["plugins"]} == {"debugger": False, "market_analyzer": True, "party_quester": True, "progression_tracker": True}
    assert settings_file(tmp_path, "debugger").read_text(encoding="utf-8") == NOW.format("false")


@pytest.mark.parametrize("on", ["true", "false"])
@pytest.mark.parametrize("by_hand", [False, True], ids=["by its button", "in its file"])
def test_whoever_turns_the_debugger_on_again_keeps_it_on(tmp_path, on, by_hand):
    """Also who had turned it off before, and turns it on by changing that one word: the comment above must not look old then."""
    write(tmp_path, "debugger", BEFORE.format(on))
    host = make(tmp_path)
    if by_hand:
        settings_file(tmp_path, "debugger").write_bytes(text_of(tmp_path, "debugger").replace("started: false", "started: true").encode("utf-8"))
    else:
        host.send({"type": "turn", "plugin": "debugger", "on": True})
    host.stop()
    for _ in range(3):
        host = make(tmp_path)
        assert entry(host, "debugger")["on"]
        host.stop()
    assert text_of(tmp_path, "debugger").replace("\r\n", "\n") == NOW.format("true")


@pytest.mark.parametrize("line", ["started: true", "started:   yes  # I want it", '"started": true', "{started: true, mine: [1, 2]}"])
@pytest.mark.parametrize("end", ["\n", "\r\n"])
def test_a_file_edited_by_hand_keeps_its_other_lines_and_comments(tmp_path, line, end):
    comment = BEFORE.splitlines()[-2]
    lines = ["# My own note.", comment, line] + ([] if line[0] == "{" else ["# Another one: started: true", "mine: [1,   2]"])
    path = settings_file(tmp_path, "debugger")
    path.parent.mkdir(parents=True)
    path.write_bytes(end.join([*lines, ""]).encode("utf-8"))
    host = make(tmp_path)
    assert not entry(host, "debugger")["on"]
    assert on_disk(tmp_path, "debugger") == {"started": False, "mine": [1, 2]}
    if line.startswith("started"):  # in another form the file is written anew, as after any change from a display
        expected = [text.replace("default: true", "default: false") if text == comment else text for text in lines]
        expected[2] = line.replace("true", "false").replace("yes", "false")
        assert text_of(tmp_path, "debugger") == end.join([*expected, ""])


def test_a_file_of_the_player_s_own_that_never_had_leafpeek_s_comment_is_left_as_it_is(tmp_path):
    write(tmp_path, "debugger", "started: true\n")
    assert entry(make(tmp_path), "debugger")["on"] and on_disk(tmp_path, "debugger") == {"started": True}


def test_no_other_plugin_is_turned_off_by_an_old_comment(tmp_path):
    """`off` says `on: false` in its manifest, as the Debugger does."""
    write(tmp_path, "off", BEFORE.format("true"))
    assert entry(make(tmp_path, "off"), "off")["on"]
    assert settings_file(tmp_path, "off").read_text(encoding="utf-8") == BEFORE.format("true")


def test_one_that_its_manifest_has_on_at_first_is_not_turned_off(tmp_path):
    """Somebody's own version of the Debugger: `default: true` is no sign of an old file there."""
    for _ in range(2):  # makes the file, then reads it
        file = settings.File(tmp_path / "debugger.yaml", "settings/plugins/debugger.yaml", "Debugger", settings.for_plugin(True, []), turned_off_once=True)
        assert file.open() == [] and file.values["started"] is True


def test_the_debugger_turned_on_out_of_an_editor_with_the_old_file_stays_on(tmp_path, running, monkeypatch):
    """The editor's save brings the old comment back while LeafPeek runs. The comment is made new again, and `started` stays as the player wrote it."""
    monkeypatch.setattr(settings, "CHECKED", 0.05)
    write(tmp_path, "debugger", BEFORE.format("true"))
    host = running(make(tmp_path))
    assert not entry(host, "debugger")["on"]
    write(tmp_path, "debugger", BEFORE.format("true"))
    until(lambda: settings_file(tmp_path, "debugger").read_text(encoding="utf-8") == NOW.format("true"))
    until(lambda: entry(host, "debugger")["on"])
    host.stop()
    assert entry(make(tmp_path), "debugger")["on"]


def test_the_debugger_is_off_also_where_the_old_file_cannot_be_written(tmp_path):
    folder = tmp_path / "read-only"
    (folder / "plugins").mkdir(parents=True)
    (folder / "plugins/debugger.yaml").write_text(BEFORE.format("true"), encoding="utf-8")
    from system_help import unwritable

    with unwritable(folder / "plugins"):  # skipped for root, who may write anyway
        host = make(tmp_path, settings_folder=folder)
        assert not entry(host, "debugger")["on"] and "settings/plugins/debugger.yaml could not be saved" in host.view()["notice"]
    assert (folder / "plugins/debugger.yaml").read_text(encoding="utf-8") == BEFORE.format("true")


def test_on_false_in_the_manifest_gives_started_false(tmp_path):
    """Criterion 12."""
    host = make(tmp_path, "off")
    assert on_disk(tmp_path, "off") == {"started": False} and not entry(host, "off")["on"]


def test_bad_values_give_their_defaults_and_are_reported(tmp_path):
    """Criterion 6, through the host."""
    write(tmp_path, "core", 'log_files_kept: 99\nscreenshots_kept: "many"\nrecord_moments: false\n')
    host = make(tmp_path, local=True)
    view = host.view()
    assert view["settings"]["log_files_kept"] == 3 and view["settings"]["screenshots_kept"] == 1000 and view["settings"]["record_moments"] is False
    assert "log_files_kept must be a whole number from 0 to 20, not 99; using 3" in view["notice"]
    assert 'screenshots_kept must be a whole number from 1 to 100000, not "many"' in view["notice"] and view["notice"].count("settings/core.yaml") == 2


def test_a_number_too_large_for_a_float_in_a_settings_file_does_not_stop_the_host(tmp_path):
    write(tmp_path, "settings", f"scale: {BIG}\n")
    write(tmp_path, "core", f"text_size: {BIG}\n")  # an earlier choice, which is offered only where it can be used
    host = make(tmp_path, "settings", local=True)
    assert entry(host, "settings")["settings"]["scale"] == 1.5 and host.view()["earlier"] == {}
    assert f"scale must be a number of at least 0.5, not {str(BIG)[:100]}…; using 1.5" in host.view()["notice"]



@pytest.mark.parametrize("text, why", [
    ("extra: " + "[" * 400 + "]" * 400 + "\n", "lists or mappings nested more than 100 deep"),
    ("screenshots_kept: &x [*x]\n", "a list or mapping that holds itself")], ids=["too deep", "holds itself"])
def test_a_core_file_nested_too_deep_or_holding_itself_does_not_stop_the_host(tmp_path, text, why):
    write(tmp_path, "core", text)
    host = make(tmp_path, local=True)  # not started
    assert f"settings/core.yaml cannot be read: it has a value that cannot be read ({why}); using the defaults" in host.view()["notice"]
    assert host.view()["settings"]["screenshots_kept"] == 1000

def test_a_font_set_the_engine_does_not_take_is_refused_naming_the_choices(tmp_path):
    """Review round 1, finding 2: the view offers `font_set`'s choices, so a display's message must keep to them."""
    host = make(tmp_path)  # not started: send checks a value before it queues anything
    with pytest.raises(ValueError) as refused:
        host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "bogus"})
    assert str(refused.value) == "core's font_set must be auto, crossover or windows, not 'bogus'"
    host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})


def test_a_number_too_large_for_a_float_from_a_display_is_refused(tmp_path):
    host = make(tmp_path, "settings")  # not started: send checks a value before it queues anything
    with pytest.raises(ValueError):
        host.send({"type": "setting", "owner": "settings", "name": "scale", "value": BIG})


# Whole numbers PyYAML reads without Python's 4300-digit limit, so that they arrive and then cannot be written (review round 1).
HEXADECIMAL, BINARY = "0x" + "f" * 4000, "0b" + "1" * 15000
UNWRITABLE = "settings/core.yaml cannot be read: it has a value that cannot be read (a whole number of more than 4300 digits)"


# The last four hide the number inside a mapping, at two depths, inside a mapping in a list, and behind a merge key inside a
# mapping (review round 2); each file also leaves out every declared setting, which the host would otherwise write in.
@pytest.mark.parametrize("text", [f"screenshots_kept: {HEXADECIMAL}\n", f"debug_pictures_kept: {BINARY}\n", f"other:\n  b: {HEXADECIMAL}\n",
                                  f"other:\n  x:\n    y: {HEXADECIMAL}\n", f"other:\n  - b: {HEXADECIMAL}\n",
                                  f"base: &b\n  k: {HEXADECIMAL}\nother:\n  <<: *b\n  j: 1\n"])
def test_a_whole_number_too_long_to_write_in_the_core_s_file_does_not_stop_the_host(tmp_path, text):
    write(tmp_path, "core", text)
    host = make(tmp_path, local=True)
    assert host.view()["settings"]["screenshots_kept"] == 1000 and host.view()["settings"]["debug_pictures_kept"] == 100
    assert f"{UNWRITABLE}; using the defaults" in host.view()["notice"]
    assert settings_file(tmp_path, "core").read_text(encoding="utf-8") == text


def test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values(tmp_path, running, monkeypatch):
    monkeypatch.setattr(settings, "CHECKED", 0.05)  # seconds between two looks at the file: 1 outside the tests
    host = running(make(tmp_path, local=True))
    text = settings_file(tmp_path, "core").read_text(encoding="utf-8")
    write(tmp_path, "core", text.replace("screenshots_kept: 1000", "screenshots_kept: 15"))
    until(lambda: host.view()["settings"]["screenshots_kept"] == 15)
    write(tmp_path, "core", text.replace("debug_pictures_kept: 100", f"debug_pictures_kept: {HEXADECIMAL}"))
    until(lambda: f"{UNWRITABLE}; keeping the values it had" in host.view()["notice"])
    assert host.view()["settings"]["screenshots_kept"] == 15 and host.view()["settings"]["debug_pictures_kept"] == 100


def test_a_plugin_s_setting_holding_a_whole_number_too_long_to_write_is_left_out(tmp_path):
    make(tmp_path, "settings")  # copies the plugin, so that its plugin.yaml can be changed
    manifest = tmp_path / "more/settings/plugin.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8") + f"  huge_limit: {{type: integer, default: 1, maximum: {HEXADECIMAL}, description: Huge.}}\n"
                        f"  huge_default: {{type: integer, default: {BINARY}, description: Huge.}}\n"
                        f"  huge_number: {{type: number, default: {HEXADECIMAL}, description: Huge.}}\n"
                        f"  huge_mapping: {{type: integer, default: {{b: {{c: {HEXADECIMAL}}}}}, description: Huge.}}\n", encoding="utf-8")
    shutil.rmtree(tmp_path / "player")
    host = make(tmp_path, "settings")
    for name in ("huge_limit", "huge_default", "huge_number", "huge_mapping"):
        assert f"settings: the setting {name} is left out: it holds a whole number of more than 4300 digits" in host.view()["notice"]
    assert list(on_disk(tmp_path, "settings")) == ["started", *SETTINGS]


def test_a_change_in_the_file_reaches_the_plugin_once(tmp_path, running, monkeypatch):
    """Criterion 7. The file is looked at every 0.05 s instead of every second. A save with the same values is taken in and
    tells the plugin nothing: a further, different change then reaches the plugin as its second tell, and a wrong tell of the
    same values would have reached it first (spec D5 of the test speed-up item)."""
    monkeypatch.setattr(settings, "CHECKED", 0.05)
    host = running(make(tmp_path, "settings"))
    until(lambda: row(host, "settings", "hello "))
    before = time.monotonic()
    text = settings_file(tmp_path, "settings").read_text(encoding="utf-8")
    write(tmp_path, "settings", text.replace("lookback_days: 7", "lookback_days: 3"))
    until(lambda: row(host, "settings", "told ") == "1")
    assert time.monotonic() - before < 3.5 and json.loads(row(host, "settings", "now "))["lookback_days"] == 3
    same = text.replace("lookback_days: 7", "lookback_days: 3") + "# the same values\n"
    write(tmp_path, "settings", same)
    taken(host, tmp_path, "settings")
    write(tmp_path, "settings", text.replace("lookback_days: 7", "lookback_days: 4"))
    until(lambda: json.loads(row(host, "settings", "now "))["lookback_days"] == 4)
    assert row(host, "settings", "told ") == "2"


def test_a_change_to_the_core_s_file_reaches_the_view_and_the_overlay_s_text_size_the_plugins(tmp_path, running, monkeypatch):
    """Criterion 8, the host's half; and the overlay's own settings' criterion 10: the text size is told, and written nowhere."""
    monkeypatch.setattr(settings, "CHECKED", 0.05)  # seconds between two looks at the file: 1 outside the tests
    host = running(make(tmp_path, "settings", local=True))
    until(lambda: row(host, "settings", "text size ") == "1.0")
    text = settings_file(tmp_path, "core").read_text(encoding="utf-8")
    write(tmp_path, "core", text.replace("screenshots_kept: 1000", "screenshots_kept: 15").replace("data_folder: ''", f"data_folder: '{tmp_path / 'elsewhere'}'"))
    until(lambda: host.view()["settings"]["screenshots_kept"] == 15)
    host.send({"type": "text_size", "size": 1.5})
    until(lambda: row(host, "settings", "text size ") == "1.5")
    assert host.view()["text_size"] == 1.5 and "text_size" not in on_disk(tmp_path, "core")
    assert "data_folder applies when LeafPeek next starts" in host.view()["notice"] and host.folder == tmp_path / "player"


def test_messages_from_a_display(tmp_path, running):
    """Criterion 9."""
    host = running(make(tmp_path, "settings"))
    until(lambda: row(host, "settings", "hello "))
    for wrong in ({"owner": "settings", "name": "lookback_days", "value": 0}, {"owner": "settings", "name": "lookback_days", "value": True},
                  {"owner": "settings", "name": "lookback_days", "value": 7.0}, {"owner": "nobody", "name": "lookback_days", "value": 3},
                  {"owner": "settings", "name": "nothing", "value": 3}, {"owner": "settings", "name": "lookback_days"}, {"owner": "settings", "name": "greeting", "value": None}):
        with pytest.raises(ValueError):
            host.send({"type": "setting", **wrong})
    host.send({"type": "setting", "owner": "settings", "name": "lookback_days", "value": 3})
    host.send({"type": "setting", "owner": "settings", "name": "scale", "value": 2})
    until(lambda: json.loads(row(host, "settings", "now ") or "{}").get("lookback_days") == 3)
    until(lambda: on_disk(tmp_path, "settings")["scale"] == 2.0)
    assert on_disk(tmp_path, "settings")["lookback_days"] == 3
    host.send({"type": "turn", "plugin": "settings", "on": False})
    until(lambda: on_disk(tmp_path, "settings")["started"] is False and not entry(host, "settings")["on"])
    host.send({"type": "text_size", "size": 1.3})
    until(lambda: host.view()["text_size"] == 1.3)


def test_an_edit_and_a_message_together_are_both_kept(tmp_path, running):
    """Criterion 10."""
    host = running(make(tmp_path, "settings"))
    until(lambda: row(host, "settings", "hello "))
    write(tmp_path, "settings", settings_file(tmp_path, "settings").read_text(encoding="utf-8").replace("lookback_days: 7", "lookback_days: 5"))
    host.send({"type": "setting", "owner": "settings", "name": "show_deals", "value": False})
    until(lambda: on_disk(tmp_path, "settings")["show_deals"] is False)
    assert on_disk(tmp_path, "settings")["lookback_days"] == 5
    until(lambda: json.loads(row(host, "settings", "now ") or "{}").get("lookback_days") == 5)


def test_crashes_write_nothing_and_turning_on_is_always_acted_on(tmp_path, running, monkeypatch):
    """Criterion 11, the host's half. The files are looked at every 0.05 s instead of every second; once both saves are taken
    in, a message the host handles on its next step shows that the step which took them in has ended."""
    monkeypatch.setattr(bridge, "CRASHES", 2)
    monkeypatch.setattr(settings, "CHECKED", 0.05)
    host = running(make(tmp_path, "crashes", "broken_command"))
    written = {name: settings_file(tmp_path, name).read_bytes() for name in ("crashes", "broken_command")}
    until(lambda: not entry(host, "crashes")["on"] and not entry(host, "broken_command")["on"], 15)
    assert {name: settings_file(tmp_path, name).read_bytes() for name in written} == written
    assert entry(host, "crashes")["started"] is True
    for name in written:  # saved again without a change: still off
        write(tmp_path, name, written[name].decode() + "# saved again\n")
    for name in written:
        taken(host, tmp_path, name)
    host.send({"type": "text_size", "size": 1.3})
    until(lambda: host.view()["text_size"] == 1.3)
    assert not entry(host, "crashes")["on"] and not entry(host, "broken_command")["on"]
    host.send({"type": "setting", "owner": "crashes", "name": "started", "value": True})
    host.send({"type": "turn", "plugin": "broken_command", "on": True})
    until(lambda: entry(host, "crashes")["on"] and entry(host, "broken_command")["on"])


def test_a_message_for_a_damaged_file_keeps_it_as_a_copy(tmp_path, running):
    """Criterion 5, the message's half."""
    write(tmp_path, "settings", "started: [\n")
    host = make(tmp_path, "settings")
    assert "settings/plugins/settings.yaml cannot be read" in host.view()["notice"] and "line 2" in host.view()["notice"]
    assert settings_file(tmp_path, "settings").read_text(encoding="utf-8") == "started: [\n"
    running(host)
    until(lambda: row(host, "settings", "hello ") == json.dumps(SETTINGS))
    host.send({"type": "setting", "owner": "settings", "name": "lookback_days", "value": 4})
    # The host moves the damaged file aside, writes the new one, and only then shows the value: looking at the files before that
    # could find the new one not there yet.
    until(lambda: entry(host, "settings")["settings"]["lookback_days"] == 4)
    (copy,) = settings_file(tmp_path, "settings").parent.glob("settings.broken-*.yaml")
    assert copy.read_text(encoding="utf-8") == "started: [\n"
    assert on_disk(tmp_path, "settings")["lookback_days"] == 4


def test_a_settings_folder_that_cannot_be_written_never_stops_the_host(tmp_path, running, caplog):
    """Criterion 18."""
    from system_help import unwritable

    folder = tmp_path / "read-only"
    folder.mkdir()
    with unwritable(folder):  # skipped for root, who may write anyway
        host = running(make(tmp_path, settings_folder=folder))
        host.send({"type": "turn", "plugin": "debugger", "on": True})
        assert "could not be saved" in caplog.text and "could not be saved" in host.view()["notice"]
        until(lambda: entry(host, "debugger")["on"] and entry(host, "progression_tracker")["panel"])
        caplog.clear()
        host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
        until(lambda: host.view()["settings"]["font_set"] == "windows")
        assert "settings/core.yaml could not be saved" in caplog.text


@pytest.mark.parametrize("block", ["[rows, scale]", "just some text"])
def test_a_settings_block_that_is_not_a_list_of_names_leaves_out_only_the_settings(tmp_path, running, caplog, block):
    """Finding D: the plugin still starts, with only `started`, and the problem is reported once."""
    more = tmp_path / "more"
    shutil.copytree(FOLDER / "settings", more / "odd")
    manifest = more / "odd" / "plugin.yaml"
    entries = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    entries.pop("settings")
    manifest.write_text(yaml.safe_dump(entries) + f"settings: {block}\n", encoding="utf-8")
    host = running(make(tmp_path))
    assert "odd" in [p["name"] for p in host.view()["plugins"]]
    until(lambda: entry(host, "odd")["on"] and row(host, "odd", "hello ") == json.dumps({}))
    assert on_disk(tmp_path, "odd") == {"started": True}
    refused = [r.getMessage() for r in caplog.records if r.getMessage().startswith("odd: its settings are left out")]
    assert len(refused) == 1


def test_a_hidden_plugin_still_gets_states_and_clicks(tmp_path, running):
    """The Progression Tracker item's criterion 2: an overlay hides a plugin on itself only. It still gets every state and
    every click (which the web page sends), so a plugin such as the Progression Tracker, which saves while it draws, keeps working."""
    from test_host import Display, flat, until as wait  # the overlay's helper, and the host tests' 15 seconds

    host = running(make(tmp_path, "counter"))

    def data():
        return entry(host, "counter")["data"] or {"states": 0, "clicks": 0}

    chosen = {"shown": {}}

    def texts(view):
        return [s.text for s in Display(view["plugins"], chosen=chosen).now(picture=(1366, 768)) if hasattr(s, "text")]

    def row(view):  # the counter's row in the settings window
        screen = Display(view["plugins"], chosen=chosen)
        screen.press("Settings", (1366, 768))
        return next(s for s in screen.window((1366, 768)).contents if getattr(s, "text", "").removeprefix("▸ ") == "counter")  # not its dock chip

    def handles(view):  # the counter's alone, beside the toolbar's
        return [s for s in Display([p for p in view["plugins"] if p["name"] == "counter"], chosen=chosen).now(picture=(1366, 768)) if getattr(s, "drag", None)]

    wait(lambda: data()["states"] >= 1)
    chosen["shown"]["counter"] = False
    hidden_at = data()["states"]
    host.send({"type": "click", "plugin": "counter", "id": "Count"})
    wait(lambda: data()["clicks"] == 1 and data()["states"] >= hidden_at + 3)
    view = host.view()
    counter = next(p for p in view["plugins"] if p["name"] == "counter")
    drawn = rows(host, "counter")[0]
    assert drawn.startswith("states ") and drawn.endswith(" clicks 1") and counter["data"]["clicks"] == 1
    assert [s["text"] for s in counter["shapes"]] == ["counter on the game"]
    assert not any(t.startswith("states ") or t in ("Count", "counter on the game") for t in texts(view)) and row(view).detail == "on, hidden"
    assert len(handles(view)) == 1  # the dock's mark: a hidden plugin has no card
    chosen["shown"]["counter"] = True
    view = host.view()
    shown = texts(view)
    assert "Count" in shown and "counter on the game" in shown and len(handles(view)) == 2
    assert any(t.startswith("states ") and t.endswith(" clicks 1") and int(t.split()[1]) >= hidden_at + 3 for t in shown)


# The view's additions for the web app: every setting's declaration and each plugin's values, so that a display can build a form.

SEVEN = ["name", "type", "default", "description", "minimum", "maximum", "restart"]


def core_names():
    """The core's settings of a host without item icons, as these tests make it: all but `item_icons` (tests/test_item_icons_host.py),
    and `pictures_per_second`, since their pictures are handed over (tests/test_picture_rate.py)."""
    return [name for name in yaml.safe_load(settings.CORE_FILE.read_text(encoding="utf-8")) if name not in ("item_icons", "pictures_per_second")]


def test_the_view_declares_the_core_s_settings_and_each_plugin_s(tmp_path):
    """Criteria 7 to 9."""
    for local, core in ((True, core_names()), (False, ["font_set"])):
        view = make(tmp_path / str(local), "settings", local=local).view()
        assert list(view["declarations"]) == ["core", *(p["name"] for p in view["plugins"])]
        assert [d["name"] for d in view["declarations"]["core"]] == core
        for owner, listed in view["declarations"].items():
            for declaration in listed:
                more = ["choices"] if (owner, declaration["name"]) == ("core", "font_set") else []
                assert list(declaration) == SEVEN + more, (owner, declaration["name"])
        by_name = {d["name"]: d for d in view["declarations"]["core"]}
        assert by_name["font_set"]["choices"] == ["auto", "crossover", "windows"] == list(CHOICES)
        if local:
            assert {k: by_name["screenshots_kept"][k] for k in ("minimum", "maximum", "restart")} == {"minimum": 1, "maximum": 100000, "restart": False}
        # Criterion 9 of the overlay's own settings: none of the overlay's is offered, and none that hides drawings of a plugin that comes with LeafPeek.
        offered = {owner: {d["name"] for d in listed} for owner, listed in view["declarations"].items()}
        assert not any({"text_size", "capture_delay", "shown"} & names for names in offered.values())
        assert not any(name.startswith("show_") for owner in BUNDLED for name in offered[owner])
        json.dumps(view, allow_nan=False)
    assert len(core_names()) == 8


def test_a_plugin_s_declarations_begin_with_started_and_follow_the_host(tmp_path):
    """Criterion 10: a `local` setting is listed only where `send` takes it."""
    folder = tmp_path / "more/nearby"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: Nearby\ncommand: [python, main.py]\nsettings:\n"
                                        "  here: {type: boolean, default: true, local: true, description: Only on this computer.}\n"
                                        "  rows: {type: integer, default: 3, description: Rows.}\n", encoding="utf-8")
    for local in (True, False):
        listed = make(tmp_path / str(local), "settings", local=local).view()["declarations"]
        assert [d["name"] for d in listed["settings"]] == ["started", *SETTINGS]
        assert listed["settings"][0]["type"] == "boolean"
    for local, names in ((True, ["started", "here", "rows"]), (False, ["started", "rows"])):
        host = leafpeek.Host(PushInput(), tmp_path / f"player-{local}", [tmp_path / "more"], local=local)
        assert [d["name"] for d in host.view()["declarations"]["nearby"]] == names


def test_each_plugin_s_values_are_in_the_view(tmp_path, running):
    """Criterion 11."""
    host = make(tmp_path, "settings")
    assert entry(host, "settings")["settings"] == {"started": True, **SETTINGS} == on_disk(tmp_path, "settings")
    for name in BUNDLED:
        assert entry(host, name)["settings"] == on_disk(tmp_path, name)
    running(host)
    host.send({"type": "setting", "owner": "settings", "name": "lookback_days", "value": 3})
    until(lambda: entry(host, "settings")["settings"]["lookback_days"] == 3)
    assert entry(host, "settings")["started"] is entry(host, "settings")["settings"]["started"] is True


# The item "the Settings page says Not saved when the host could not write the file": the view's `unsaved`.


def test_the_view_names_the_values_the_host_holds_but_could_not_write(tmp_path, running):
    """Criteria 1 and 2: only the value that is not in the file is named, beside the value itself, and no longer once it is written."""
    from system_help import unwritable

    folder = tmp_path / "read-only"
    host = running(make(tmp_path, "settings", settings_folder=folder, local=True))
    assert host.view()["unsaved"] == {}
    with unwritable(folder), unwritable(folder / "plugins"):  # skipped for root, who may write anyway
        host.send({"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 15})
        host.send({"type": "setting", "owner": "settings", "name": "rows_shown", "value": 12})
        until(lambda: entry(host, "settings")["settings"]["rows_shown"] == 12)
        assert host.view()["settings"]["screenshots_kept"] == 15
        assert host.view()["unsaved"] == {"core": ["screenshots_kept"], "settings": ["rows_shown"]}
    host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})  # writes the whole file, screenshots_kept too
    until(lambda: host.view()["settings"]["font_set"] == "windows")
    assert host.view()["unsaved"] == {"settings": ["rows_shown"]}
    assert yaml.safe_load((folder / "core.yaml").read_text(encoding="utf-8"))["screenshots_kept"] == 15
