"""Settings: declarations, values, and one owner's file (leafpeek/host/settings.py)."""

from __future__ import annotations

import errno
import json
import os
import re
import stat
import time
from datetime import date
from pathlib import Path

import pytest
import yaml

from leafpeek.host import settings

GOOD = {
    "shown_rows": {"type": "integer", "default": 7, "minimum": 1, "maximum": 30, "description": "Rows shown."},
    "scale": {"type": "number", "default": 1.5, "minimum": 0.5, "description": "How large."},
    "enabled": {"type": "boolean", "default": True, "description": "Whether it works."},
    "greeting": {"type": "text", "default": "", "description": "What it says."},
}
BIG = 10**400  # a whole number of 401 digits: too large for a float, but well under Python's 4300-digit limit for reading one


def declared(block, core=False):
    found, problems = settings.declarations(block, "tester", core=core)
    return [s.name for s in found], problems


def test_one_setting_of_each_type_is_kept_in_the_order_declared():
    assert declared(GOOD) == (["shown_rows", "scale", "enabled", "greeting"], [])


@pytest.mark.parametrize("change, rule", [
    ({"default": None}, "default"), ("no default", "default"), ("no description", "description"),
    ({"default": 40}, "from 1 to 30"), ({"type": "choice"}, "type"), ({"type": "list"}, "type"),
    ({"restart": True}, "restart"), ({"description": "two\nlines"}, "one line"), ({"description": "x" * 201}, "200"),
    ({"minimum": 9, "maximum": 3}, "minimum"), ({"longest": 3}, "longest")])
def test_a_declaration_that_breaks_a_rule_is_left_out_and_the_others_stay(change, rule):
    one = dict(GOOD["shown_rows"])
    if change == "no default":
        del one["default"]
    elif change == "no description":
        del one["description"]
    else:
        one.update(change)
    names, problems = declared({**GOOD, "shown_rows": one})
    assert names == ["scale", "enabled", "greeting"]
    assert len(problems) == 1 and "tester" in problems[0] and "shown_rows" in problems[0] and rule in problems[0]


@pytest.mark.parametrize("change, text", [({"default": BIG}, "its default"), ({"minimum": -BIG}, "its minimum must be a number"),
                                          ({"maximum": BIG}, "its maximum must be a number")])
def test_a_number_s_default_or_limit_too_large_for_a_float_leaves_out_only_that_setting(change, text):
    names, problems = declared({**GOOD, "scale": {**GOOD["scale"], **change}})
    assert names == ["shown_rows", "enabled", "greeting"]
    assert len(problems) == 1 and "tester" in problems[0] and "scale" in problems[0] and text in problems[0]


# A whole number with more digits than Python writes out (4300), as PyYAML builds one from a hexadecimal spelling: it never
# reaches Python's digit limit on the way in, only on the way out.
LONG = int("f" * 4000, 16)
TOO_LONG = "it holds a whole number of more than 4300 digits"


@pytest.mark.parametrize("owner, change", [
    ("scale", {"default": LONG}), ("scale", {"minimum": -LONG}), ("scale", {"maximum": LONG}),
    ("shown_rows", {"default": LONG, "minimum": None, "maximum": None}), ("shown_rows", {"maximum": LONG}),
    ("shown_rows", {"minimum": -LONG}), ("greeting", {"type": LONG}), ("greeting", {LONG: 1}), ("greeting", {"description": [LONG]}),
    # inside a mapping, at two depths, and a mapping inside a list (review round 2)
    ("greeting", {"default": {"b": LONG}}), ("greeting", {"default": {"x": {"y": LONG}}}), ("greeting", {"default": [{"b": LONG}]})])
def test_a_declaration_holding_a_whole_number_too_long_to_write_is_left_out_plainly(owner, change):
    entry = {key: value for key, value in {**GOOD[owner], **change}.items() if value is not None}
    names, problems = declared({**GOOD, owner: entry})
    assert names == [name for name in GOOD if name != owner]
    assert problems == [f"tester: the setting {owner} is left out: {TOO_LONG}"]


def test_a_setting_whose_name_is_a_whole_number_too_long_to_write_is_left_out_plainly():
    names, problems = declared({**GOOD, LONG: GOOD["scale"]})
    assert names == list(GOOD)
    assert problems == ["tester: a setting is left out: its name is a whole number of more than 4300 digits"]


def test_a_whole_number_setting_may_have_any_whole_number_as_a_limit():
    block = {"many": {"type": "integer", "default": 1, "minimum": 1, "maximum": BIG, "description": "Many."}}
    assert declared(block) == (["many"], [])
    many = settings.declarations(block, "tester")[0][0]
    assert many.allowed() == f"a whole number from 1 to {BIG}" and many.fit(BIG) == (True, BIG)


def test_restart_is_allowed_for_the_core_only():
    block = {"later": {"type": "boolean", "default": True, "restart": True, "description": "Later."}}
    assert declared(block, core=True) == (["later"], [])
    assert declared(block)[0] == []


@pytest.mark.parametrize("name", ["on", "no", "started", "Shown", "2x", "a" * 41, "yes", "null"])
def test_names_that_yaml_or_the_core_would_take_are_refused(name):
    block = yaml.safe_load(f"{name}:\n  type: boolean\n  default: true\n  description: A setting.\nfine:\n  type: boolean\n  default: true\n  description: Fine.")
    names, problems = declared(block)
    assert names == ["fine"] and len(problems) == 1 and "tester" in problems[0]


def test_every_plugin_gets_started_and_shown_first():
    found, _ = settings.declarations(GOOD, "tester")
    every = settings.for_plugin(False, found)
    assert [(s.name, s.default) for s in every[:2]] == [("started", False), ("shown", True)] and len(every) == 6


def setting(name="shown_rows"):
    found, _ = settings.declarations(GOOD, "tester")
    return next(s for s in found if s.name == name)


@pytest.mark.parametrize("name, value, used", [("shown_rows", 3, 3), ("scale", 2, 2.0), ("scale", 0.75, 0.75), ("enabled", False, False), ("greeting", "hi", "hi")])
def test_values_that_fit(name, value, used):
    fits, value = setting(name).fit(value)
    assert fits and value == used and type(value) is type(used)


@pytest.mark.parametrize("name, value", [("shown_rows", 0), ("shown_rows", 31), ("shown_rows", True), ("shown_rows", 7.0), ("shown_rows", "7"),
                                         ("scale", float("inf")), ("scale", float("nan")), ("scale", 0.1), ("scale", False), ("enabled", 1), ("enabled", "yes"), ("greeting", 3)])
def test_values_that_do_not_fit(name, value):
    assert setting(name).fit(value) == (False, None)


def test_a_number_too_large_for_a_float_does_not_fit():
    assert setting("scale").fit(BIG) == (False, None) and setting("scale").fit(-BIG) == (False, None)
    fits, value = settings.Setting("big", "number", 1.0, "Big.").fit(10**300)  # a large whole number a float can hold still fits
    assert fits and value == 1e300 and type(value) is float


def test_a_problem_names_the_file_the_setting_the_value_and_what_is_allowed():
    assert settings.problem("settings/plugins/x.yaml", setting(), "seven") == \
        'settings/plugins/x.yaml: shown_rows must be a whole number from 1 to 30, not "seven"; using 7'
    assert "put it in quotes" in settings.problem("f", setting("greeting"), False)


def test_a_value_is_written_as_the_player_would_write_it():
    assert settings.written("red") == '"red"'
    assert settings.written(7) == "7"
    assert settings.written(None) == "null"
    assert not hasattr(settings, "shown")  # logs.shown(path) is the only function of that name


def core():
    found, problems = settings.core_declarations()
    assert problems == []
    return {s.name: s for s in found}


def test_the_core_s_declarations_read_without_problems():
    every = core()
    assert list(every) == ["data_folder", "text_size", "capture_delay", "pictures_per_second", "font_set", "record_moments", "debug_pictures", "log_file_kb", "log_files_kept",
                           "screenshots_kept", "debug_pictures_kept", "item_icons"]
    assert every["data_folder"].restart and every["data_folder"].local and not every["text_size"].local
    assert every["font_set"].restart and not every["font_set"].local  # a host fed by a browser may need to force it most
    assert all(every[name].restart and every[name].local for name in ("log_file_kb", "log_files_kept"))
    assert (every["log_file_kb"].default, every["log_file_kb"].minimum, every["log_file_kb"].maximum) == (1024, 10, 102400)
    assert (every["log_files_kept"].default, every["log_files_kept"].minimum, every["log_files_kept"].maximum) == (3, 0, 20)
    for name, limits in (("screenshots_kept", (1000, 1, 100000)), ("debug_pictures_kept", (100, 1, 10000))):  # the screenshot limit's
        assert (every[name].default, every[name].minimum, every[name].maximum) == limits and every[name].local and not every[name].restart
    capture_delay, text_size = every["capture_delay"], every["text_size"]
    assert settings.problem("settings/core.yaml", capture_delay, 99) == "settings/core.yaml: capture_delay must be a whole number from 0 to 30, not 99; using 0"
    assert settings.problem("settings/core.yaml", text_size, "big") == 'settings/core.yaml: text_size must be a number from 0.6 to 2.5, not "big"; using 1.0'


def test_the_written_text_has_a_comment_above_each_setting_and_reads_back_as_the_values():
    found, _ = settings.declarations(GOOD, "tester")
    every = settings.for_plugin(True, found)
    values = {s.name: s.default for s in every} | {"scale": 1.23456}
    text = settings.render("Tester", every, values, {"colour": "red"})
    lines = text.splitlines()
    assert lines[0].startswith("# Settings of Tester.")
    for s in every:
        at = lines.index(next(line for line in lines if line.startswith(f"{s.name}:")))
        assert lines[at - 1].startswith("# ") and "default:" in lines[at - 1]
    assert "# Rows shown. (a whole number from 1 to 30; default: 7)" in lines
    read = yaml.safe_load(text)
    assert read == {**values, "colour": "red"} and list(read)[-1] == "colour"  # 1.23456 keeps every digit
    assert "not a setting of this version" in lines[lines.index("colour: red") - 1].lower()


def test_the_core_s_file_warns_about_windows_paths_and_says_what_applies_later():
    every = list(core().values())
    text = settings.render("LeafPeek", every, {s.name: s.default for s in every}, {})
    comment = text.splitlines()[text.splitlines().index("data_folder: ''") - 1]
    assert "On Windows, write it with / between folders." in comment and "double quotes" not in comment
    assert "applies when LeafPeek next starts" in comment and "default: empty" in comment


def test_the_data_folder_s_advice_holds_in_a_file_and_on_a_page():
    """The view's additions, criterion 17: the advice is about folders, not about YAML's quotes."""
    description = settings.core_setting("data_folder").description
    assert description == ("Folder for recordings and other collected data; empty means the LeafPeek folder. Nothing already there moves. "
                           "On Windows, write it with / between folders.")
    assert "double quotes" not in description and "single quotes" not in description


@pytest.mark.parametrize("data", ["﻿shown_rows: 3\r\nenabled: false\r\n".encode(), b"shown_rows: 3\nenabled: false\n", b"shown_rows: 3\renabled: false\r"])
def test_windows_forms_of_a_file_are_read(data):
    assert settings.parse(data) == ({"shown_rows": 3, "enabled": False}, "")


@pytest.mark.parametrize("data, why", [(b"started: [\n", "line 2"), (b"- 1\n- 2\n", "not a list of names"), (b"\xff\xfe", "UTF-8")])
def test_a_file_that_cannot_be_read_says_why(data, why):
    found, problem = settings.parse(data)
    assert found is None and why in problem


def test_an_empty_file_holds_no_values():
    assert settings.parse(b"") == ({}, "")


# One owner's file -------------------------------------------------------------------------------------------------


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def plugin_file(folder, first=None, replace=os.replace):
    found, _ = settings.declarations({**GOOD, "lookback_days": {"type": "integer", "default": 7, "minimum": 1, "maximum": 30, "description": "Days."},
                                      "show_deals": {"type": "boolean", "default": True, "description": "Deals."}}, "tester")
    return settings.File(folder / "settings/plugins/tester.yaml", "settings/plugins/tester.yaml", "Tester", settings.for_plugin(True, found), first=first,
                         replace=replace, sleep=lambda seconds: None)


def on_disk(file):
    return yaml.safe_load(file.path.read_text(encoding="utf-8"))


def test_a_missing_file_is_written_with_the_defaults(tmp_path):
    file = plugin_file(tmp_path)
    assert file.open() == []
    assert on_disk(file) == file.values == {"started": True, "shown": True, "shown_rows": 7, "scale": 1.5, "enabled": True, "greeting": "", "lookback_days": 7, "show_deals": True}


def test_first_values_are_used_only_when_the_file_is_made(tmp_path):
    file = plugin_file(tmp_path, first={"shown_rows": 3, "scale": "big"})
    file.open()
    assert on_disk(file)["shown_rows"] == 3 and on_disk(file)["scale"] == 1.5
    again = plugin_file(tmp_path, first={"shown_rows": 9})
    again.open()
    assert again.values["shown_rows"] == 3


def write(file, text):
    file.path.parent.mkdir(parents=True, exist_ok=True)
    file.path.write_text(text, encoding="utf-8")


def test_a_missing_setting_is_added_and_the_others_kept(tmp_path):
    """Criterion 3."""
    file = plugin_file(tmp_path)
    write(file, "started: false\nlookback_days: 3\n")
    assert file.open() == []
    assert on_disk(file)["shown"] is True and on_disk(file)["started"] is False and on_disk(file)["lookback_days"] == 3


def test_a_name_that_is_not_declared_is_kept(tmp_path):
    """Criterion 4."""
    file = plugin_file(tmp_path)
    write(file, "colour: red\n")
    assert file.open() == []
    file.set("lookback_days", 3)
    text = file.path.read_text(encoding="utf-8")
    assert on_disk(file)["colour"] == "red" and "not a setting of this version" in text.splitlines()[text.splitlines().index("colour: red") - 1].lower()


def test_a_bad_value_gives_that_setting_s_default_only(tmp_path):
    file = plugin_file(tmp_path)
    write(file, 'lookback_days: "seven"\nshown_rows: 3\n')
    problems = file.open()
    assert problems == ['settings/plugins/tester.yaml: lookback_days must be a whole number from 1 to 30, not "seven"; using 7']
    assert file.values["lookback_days"] == 7 and file.values["shown_rows"] == 3


TOO_LARGE = f"settings/plugins/tester.yaml: scale must be a number of at least 0.5, not {str(BIG)[:100]}…; using 1.5"


def test_a_number_too_large_for_a_float_in_a_file_gives_the_default(tmp_path):
    file = plugin_file(tmp_path)
    write(file, f"scale: {BIG}\n")
    assert file.open() == [TOO_LARGE]
    assert file.values["scale"] == 1.5


# A date that does not exist, and a whole number with more digits than Python reads as one (4300).
@pytest.mark.parametrize("text", ["lookback_days: 2024-02-30\n", "lookback_days: 1" + "0" * 4301 + "\n"])
def test_a_value_yaml_cannot_build_makes_the_file_unreadable(tmp_path, text):
    found, why = settings.parse(text.encode())
    assert found is None and why.startswith("it has a value that cannot be read (")
    file = plugin_file(tmp_path)
    write(file, text)
    problems = file.open()
    assert len(problems) == 1
    assert problems[0].startswith("settings/plugins/tester.yaml cannot be read: it has a value that cannot be read (")
    assert problems[0].endswith("; using the defaults")
    assert file.values == {"started": True, "shown": True, "shown_rows": 7, "scale": 1.5, "enabled": True, "greeting": "", "lookback_days": 7, "show_deals": True}
    assert settings.read_values(file.path) == {}


# PyYAML reads these spellings of a whole number without Python's 4300-digit limit, so the number arrives, and then nothing can
# write it (`str`, `json.dumps` and PyYAML's own writer all fail). A decimal one is stopped by PyYAML itself; it is given the
# same plain reason. The last two hide it where no setting is: under a name that is not declared, and as a name (written
# with `?`, as YAML wants for a name longer than 1024 letters).
UNWRITABLE = "it has a value that cannot be read (a whole number of more than 4300 digits)"
SPELLINGS = {"hexadecimal": "0x" + "f" * 4000, "binary": "0b" + "1" * 15000, "octal": "0" + "7" * 6000, "base 60": "1" + ":59" * 2500,
             "decimal": "1" + "0" * 4301}


@pytest.mark.parametrize("text", [f"scale: {SPELLINGS['hexadecimal']}\n", f"shown_rows: {SPELLINGS['binary']}\n",
                                  f"lookback_days: {SPELLINGS['octal']}\n", f"scale: {SPELLINGS['base 60']}\n",
                                  f"shown_rows: {SPELLINGS['decimal']}\n", f"other:\n  - 1\n  - {SPELLINGS['hexadecimal']}\n",
                                  f"? {SPELLINGS['binary']}\n: 1\n",
                                  # inside a mapping, at two depths; a mapping inside a list; a merge key inside a mapping
                                  # (review round 2)
                                  f"other:\n  b: {SPELLINGS['hexadecimal']}\n", f"other:\n  x:\n    y: {SPELLINGS['hexadecimal']}\n",
                                  f"other:\n  - b: {SPELLINGS['hexadecimal']}\n",
                                  f"base: &b\n  k: {SPELLINGS['hexadecimal']}\nother:\n  <<: *b\n  j: 1\n"])
def test_a_whole_number_too_long_to_write_makes_the_file_unreadable(tmp_path, text):
    assert settings.parse(text.encode()) == (None, UNWRITABLE)
    file = plugin_file(tmp_path)
    write(file, text)
    assert file.open() == [f"settings/plugins/tester.yaml cannot be read: {UNWRITABLE}; using the defaults"]
    assert file.values == {"started": True, "shown": True, "shown_rows": 7, "scale": 1.5, "enabled": True, "greeting": "", "lookback_days": 7, "show_deals": True}
    assert file.path.read_text(encoding="utf-8") == text  # kept as the player wrote it
    assert settings.read_values(file.path) == {}


def test_a_whole_number_too_long_to_write_while_running_keeps_the_values_it_had(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    write(file, file.path.read_text(encoding="utf-8").replace("shown_rows: 7", "shown_rows: 3"))
    clock.now += 1
    file.check(clock())
    clock.now += 1
    assert file.check(clock()) == ({"shown_rows": 3}, [])
    write(file, file.path.read_text(encoding="utf-8").replace("shown_rows: 3", f"shown_rows: {SPELLINGS['hexadecimal']}"))
    clock.now += 1
    assert file.check(clock()) == ({}, [])
    clock.now += 1
    assert file.check(clock()) == ({}, [f"settings/plugins/tester.yaml cannot be read: {UNWRITABLE}; keeping the values it had"])
    assert file.values["shown_rows"] == 3



# Lists or mappings nested more than 100 deep, the file's own top mapping counted, or a list or mapping that holds itself:
# PyYAML gives up on the first past about 490 levels, its writer past about 330, and `json.dumps` on the second at once.
TOO_DEEP = "it has a value that cannot be read (lists or mappings nested more than 100 deep)"
ITSELF = "it has a value that cannot be read (a list or mapping that holds itself)"
DEFAULTS = {"started": True, "shown": True, "shown_rows": 7, "scale": 1.5, "enabled": True, "greeting": "", "lookback_days": 7, "show_deals": True}


def nested(n):
    """`a:` holding `n` lists, one inside the other: `n + 1` deep with the file's own top mapping."""
    return "a: " + "[" * n + "]" * n + "\n"


def alias_chain(n):
    """Each line shallow, but `a<n>` holds `a<n-1>`, which holds `a<n-2>`, and so on: `n + 2` deep."""
    return "a0: &a0 []\n" + "".join(f"a{i}: &a{i} [*a{i - 1}]\n" for i in range(1, n + 1))


@pytest.mark.parametrize("text", [nested(100), nested(5000), "a: " + "{b: " * 100 + "1" + "}" * 100 + "\n", alias_chain(150)],
                         ids=["101 deep", "too deep for PyYAML", "mappings", "alias chain"])
def test_a_file_nested_too_deep_cannot_be_read(tmp_path, text):
    assert settings.parse(text.encode()) == (None, TOO_DEEP)
    file = plugin_file(tmp_path)
    write(file, text)
    assert file.open() == [f"settings/plugins/tester.yaml cannot be read: {TOO_DEEP}; using the defaults"]
    assert file.values == DEFAULTS
    assert file.path.read_text(encoding="utf-8") == text  # kept as the player wrote it
    assert settings.read_values(file.path) == {}


@pytest.mark.timing
def test_repeated_aliases_too_deep_are_refused_quickly():
    """Each line holds the one above twice, so written out in full the last would hold 2 ** 400 lists; walked once per list
    that YAML made, it is 401. The fastest of five refusals after one unmeasured one, so that a busy machine does not fail it
    (`parse` keeps nothing between calls)."""
    text = "l0: &l0 [x]\n" + "".join(f"l{i}: &l{i} [*l{i - 1}, *l{i - 1}]\n" for i in range(1, 401))
    found, why = settings.parse(text.encode())
    took = float("inf")
    for _ in range(5):
        began = time.perf_counter()
        settings.parse(text.encode())
        took = min(took, time.perf_counter() - began)
    # compared one at a time: on a failure pytest would otherwise try to describe the whole value
    assert found is None and why == TOO_DEEP and took < 2


def test_a_file_100_deep_is_read_and_written_back(tmp_path):
    """The other side of the limit: 99 lists under `a`, 100 deep with the top mapping, are read, and kept when the file is
    written again with every setting."""
    found, why = settings.parse(nested(99).encode())
    assert why == "" and found["a"] == settings.parse(nested(99).encode())[0]["a"]
    deepest, levels = found["a"], 1
    while deepest:
        deepest, levels = deepest[0], levels + 1
    assert levels == 99
    file = plugin_file(tmp_path)
    write(file, nested(99))
    assert file.open() == []
    assert settings.parse(file.path.read_bytes())[0]["a"] == found["a"] and on_disk(file)["shown_rows"] == 7


@pytest.mark.parametrize("text", ["a: &x [*x]\n", "a: &x {b: *x}\n", "scale: &x [*x]\n"], ids=["list", "mapping", "a setting's place"])
def test_a_value_that_holds_itself_cannot_be_read(tmp_path, text):
    assert settings.parse(text.encode()) == (None, ITSELF)
    file = plugin_file(tmp_path)
    write(file, text)
    assert file.open() == [f"settings/plugins/tester.yaml cannot be read: {ITSELF}; using the defaults"]
    assert file.values == DEFAULTS


def test_a_file_nested_too_deep_while_running_keeps_the_values_it_had(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    write(file, file.path.read_text(encoding="utf-8") + nested(400))
    clock.now += 1
    assert file.check(clock()) == ({}, [])
    clock.now += 1
    assert file.check(clock()) == ({}, [f"settings/plugins/tester.yaml cannot be read: {TOO_DEEP}; keeping the values it had"])
    file.set("shown_rows", 3)  # the refused file is kept beside it, and the file written again
    assert len(list(file.path.parent.glob("tester.broken-*.yaml"))) == 1 and on_disk(file)["shown_rows"] == 3


def _deep_list(levels):
    value = []
    for _ in range(levels - 1):
        value = [value]
    return value


def _itself():
    value = []
    value.append(value)
    return value


@pytest.mark.parametrize("default, why", [
    ("100 deep", "lists or mappings nested more than 100 deep"), ("60,000 deep", "lists or mappings nested more than 100 deep"),
    ("holds itself", "a list or mapping that holds itself")])
def test_a_declaration_nested_too_deep_or_holding_itself_is_left_out(default, why):
    # Made here rather than in the list above, so that pytest never writes a 60,000-deep list into a test's name.
    value = {"100 deep": lambda: _deep_list(100), "60,000 deep": lambda: _deep_list(60_000), "holds itself": _itself}[default]()
    names, problems = declared({**GOOD, "scale": {**GOOD["scale"], "default": value}})
    assert names == ["shown_rows", "enabled", "greeting"]
    assert problems == [f"tester: the setting scale is left out: it holds {why}"]

def test_a_damaged_file_at_start_gives_every_default_and_is_kept_and_copied_before_a_write(tmp_path):
    """Criterion 5, at start."""
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\nstarted: [\n")
    problems = file.open()
    assert len(problems) == 1 and "cannot be read" in problems[0] and "line 3" in problems[0]
    assert file.values["lookback_days"] == 7 and file.path.read_text(encoding="utf-8") == "lookback_days: 3\nstarted: [\n"
    file.set("lookback_days", 4)
    copies = list(file.path.parent.glob("tester.broken-*.yaml"))
    assert len(copies) == 1 and copies[0].read_text(encoding="utf-8") == "lookback_days: 3\nstarted: [\n" and on_disk(file)["lookback_days"] == 4


def test_a_change_is_taken_in_only_when_it_is_the_same_at_two_checks(tmp_path):
    """Criterion 7, the two-checks rule."""
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    assert file.check(clock()) == ({}, [])
    for number in range(5):  # rewritten between every two checks
        write(file, f"lookback_days: {number + 2}\n")
        clock.now += 1
        assert file.check(clock()) == ({}, [])
    assert file.values["lookback_days"] == 7
    clock.now += 1
    assert file.check(clock()) == ({"lookback_days": 6}, [])


def test_a_change_is_taken_in_and_only_once(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    write(file, file.path.read_text(encoding="utf-8").replace("lookback_days: 7", "lookback_days: 3"))
    clock.now += 1
    assert file.check(clock()) == ({}, [])
    clock.now += 0.5  # not yet a second later: not even looked at
    assert file.check(clock()) == ({}, [])
    clock.now += 0.5
    assert file.check(clock()) == ({"lookback_days": 3}, [])
    write(file, file.path.read_text(encoding="utf-8") + "\n")  # saved again with the same values
    for _ in range(3):
        clock.now += 1
        assert file.check(clock()) == ({}, [])


def test_while_running_a_damaged_file_keeps_the_last_good_values_and_is_reported_once(tmp_path):
    """Criterion 5, while running."""
    clock, file = Clock(), plugin_file(tmp_path)
    write(file, "lookback_days: 3\n")
    file.open()
    write(file, "lookback_days: [\n")
    found = []
    for _ in range(5):
        clock.now += 1
        found.append(file.check(clock()))
    assert [changed for changed, _ in found] == [{}] * 5 and sum(len(problems) for _, problems in found) == 1
    assert file.values["lookback_days"] == 3


def test_a_number_too_large_for_a_float_while_running_keeps_the_host_going(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    write(file, file.path.read_text(encoding="utf-8").replace("scale: 1.5", f"scale: {BIG}"))
    clock.now += 1
    assert file.check(clock()) == ({}, [])
    clock.now += 1
    assert file.check(clock()) == ({}, [TOO_LARGE])
    assert file.values["scale"] == 1.5


def test_a_deleted_file_is_written_again_with_the_defaults_and_the_remembered_started(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    write(file, "started: false\nlookback_days: 3\n")
    file.open()
    file.path.unlink()
    clock.now += 1
    assert file.check(clock()) == ({}, []) and not file.path.exists()  # an editor may be in the middle of saving
    clock.now += 1
    assert file.check(clock()) == ({"lookback_days": 7}, [])
    assert on_disk(file)["started"] is False and on_disk(file)["lookback_days"] == 7


def test_an_edit_and_a_change_from_a_display_are_both_kept(tmp_path):
    """Criterion 10, at the level of one file."""
    file = plugin_file(tmp_path)
    file.open()
    write(file, file.path.read_text(encoding="utf-8").replace("lookback_days: 7", "lookback_days: 5"))
    changed, problems = file.set("show_deals", False)
    assert changed == {"lookback_days": 5, "show_deals": False} and problems == []
    assert on_disk(file)["lookback_days"] == 5 and on_disk(file)["show_deals"] is False


def test_its_own_write_is_not_taken_for_the_player_s(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path)
    file.open()
    file.set("lookback_days", 4)
    for _ in range(3):
        clock.now += 1
        assert file.check(clock()) == ({}, [])


def test_a_folder_that_cannot_be_written_keeps_the_values_for_the_run(tmp_path):
    """Criterion 18, at the level of one file."""
    from system_help import unwritable

    (tmp_path / "settings").mkdir()
    with unwritable(tmp_path / "settings"):  # skipped for root, who may write anyway
        file = plugin_file(tmp_path)
        problems = file.open()
        assert len(problems) == 1 and "could not be saved" in problems[0] and file.values["lookback_days"] == 7
        changed, problems = file.set("lookback_days", 4)
        assert changed == {"lookback_days": 4} and "could not be saved" in problems[0] and file.values["lookback_days"] == 4


def test_a_replacement_that_keeps_failing_is_tried_three_times_and_reported(tmp_path):
    tries = []

    def replace(source, target):
        tries.append(1)
        raise PermissionError("held open by another program")

    file = plugin_file(tmp_path, replace=replace)
    problems = file.open()
    assert len(tries) == 3 and "could not be saved" in problems[0] and not list(file.path.parent.glob("*.tmp"))


# Review round 1 --------------------------------------------------------------------------------------------------


def small_file(folder, declaration):
    found, problems = settings.declarations({"small": declaration}, "tester")
    assert problems == []
    return settings.File(folder / "small.yaml", "small.yaml", "Small", found, sleep=lambda seconds: None)


def ratio_file(folder, first=None):
    found, problems = settings.declarations({"ratio": {"type": "number", "default": 0.5, "minimum": 0, "maximum": 1, "description": "Ratio."},
                                             "rows": {"type": "integer", "default": 3, "minimum": 1, "maximum": 30, "description": "Rows."}}, "tester")
    assert problems == []
    return settings.File(folder / "ratio.yaml", "ratio.yaml", "Ratio", found, first=first, sleep=lambda seconds: None)


def test_a_setting_of_another_version_is_kept_exactly(tmp_path):
    """A name that is not a setting of this version is written back exactly as it was read, digits included."""
    file = ratio_file(tmp_path)
    write(file, "rows: 3\nold_ratio: 0.123456789012349\n")
    assert file.open() == []
    lines = file.path.read_text(encoding="utf-8").splitlines()
    assert lines[lines.index(settings.NOT_DECLARED) + 1] == "old_ratio: 0.123456789012349"
    file.set("rows", 4)
    lines = file.path.read_text(encoding="utf-8").splitlines()
    assert lines[lines.index(settings.NOT_DECLARED) + 1] == "old_ratio: 0.123456789012349"
    assert on_disk(file)["old_ratio"] == 0.123456789012349


@pytest.mark.parametrize("default", [0.004, 0.000125, 12345.678, 0.7934999999999999])
def test_a_number_is_written_with_its_meaning(tmp_path, default):
    """Finding B: a small default is not rounded away, so the file made with the defaults reads back with no problems. A
    declared default is written as declared, digits included (0.7934999999999999 is not shortened)."""
    file = small_file(tmp_path, {"type": "number", "default": default, "minimum": 0, "description": "Small."})
    assert file.open() == []
    assert on_disk(file) == {"small": default}
    again = small_file(tmp_path, {"type": "number", "default": default, "minimum": 0, "description": "Small."})
    assert again.open() == [] and again.values == {"small": default}


def test_a_number_with_a_long_tail_is_written_short():
    """Only the settings named in `shorten` are shortened; any other number is written exactly."""
    every = settings.declarations({"scale": GOOD["scale"]}, "tester")[0]
    assert "scale: 0.7935\n" in settings.render("Tester", every, {"scale": 0.7934999999999999}, {}, shorten={"scale"})
    assert "scale: 0.7934999999999999\n" in settings.render("Tester", every, {"scale": 0.7934999999999999}, {})


def test_a_written_number_always_passes_its_own_setting_s_checks(tmp_path):
    """Finding B: 0.1 + 0.2 is 0.30000000000000004; written short it would fall below its own minimum. It goes through a
    display's change, because only a number LeafPeek worked out is shortened, and a default is not."""
    lowest = 0.1 + 0.2
    declaration = {"type": "number", "default": 0.5, "minimum": lowest, "description": "Small."}
    file = small_file(tmp_path, declaration)
    assert file.open() == []
    file.set("small", lowest)
    assert on_disk(file) == {"small": lowest}
    again = small_file(tmp_path, declaration)
    assert again.open() == [] and again.values == {"small": lowest}


def test_a_number_the_player_typed_is_written_back_exactly(tmp_path):
    file = ratio_file(tmp_path)
    write(file, "ratio: 0.123456789012349\nrows: 3\n")
    assert file.open() == []
    file.set("rows", 4)
    assert "ratio: 0.123456789012349\n" in file.path.read_text(encoding="utf-8")
    assert on_disk(file)["ratio"] == 0.123456789012349


def test_a_number_leafpeek_worked_out_is_written_short(tmp_path):
    """A display's change, and a first value, are shortened in the file but kept in full in `values`."""
    file = ratio_file(tmp_path)
    assert file.open() == []
    file.set("ratio", 0.7934999999999999)
    assert "ratio: 0.7935\n" in file.path.read_text(encoding="utf-8")
    assert file.values["ratio"] == 0.7934999999999999
    folder = tmp_path / "first"
    first = ratio_file(folder, first={"ratio": 0.7934999999999999})
    assert first.open() == []
    assert "ratio: 0.7935\n" in first.path.read_text(encoding="utf-8")


def test_a_number_the_player_typed_over_a_display_s_change_is_kept_exactly(tmp_path):
    file = ratio_file(tmp_path)
    assert file.open() == []
    file.set("ratio", 0.7934999999999999)
    write(file, file.path.read_text(encoding="utf-8").replace("ratio: 0.7935", "ratio: 0.123456789012349"))
    file.set("rows", 5)
    assert "ratio: 0.123456789012349\n" in file.path.read_text(encoding="utf-8")
    assert file.values["ratio"] == 0.123456789012349


def test_a_deleted_file_is_written_again_with_the_defaults_in_full(tmp_path):
    """After a deleted file goes back to the defaults, no setting counts as worked out any more."""
    file = small_file(tmp_path, {"type": "number", "default": 0.7934999999999999, "minimum": 0, "description": "Small."})
    assert file.open() == []
    file.set("small", 0.5)
    file.path.unlink()
    assert file.check(10.0) == ({}, [])
    changes, problems = file.check(20.0)
    assert changes == {"small": 0.7934999999999999} and problems == []
    assert "small: 0.7934999999999999\n" in file.path.read_text(encoding="utf-8")


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="a file without read permission")
def test_a_file_that_cannot_be_opened_counts_as_damaged_and_is_kept_as_a_copy(tmp_path):
    """Finding C: no read permission is treated as a damaged file, so the next write keeps it beside the new one."""
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\n")
    file.path.chmod(0)
    try:
        problems = file.open()
        assert len(problems) == 1 and "cannot be read" in problems[0] and file.values["lookback_days"] == 7
        assert file.check(2000.0) == ({}, []) and file.check(2001.0) == ({}, [])  # still unreadable: nothing changes
        changed, problems = file.set("lookback_days", 4)
        assert changed == {"lookback_days": 4} and problems == []
        copies = list(file.path.parent.glob("tester.broken-*.yaml"))
        assert len(copies) == 1
        copies[0].chmod(stat.S_IRUSR | stat.S_IWUSR)
        assert copies[0].read_text(encoding="utf-8") == "lookback_days: 3\n" and on_disk(file)["lookback_days"] == 4
    finally:
        for path in file.path.parent.iterdir():
            path.chmod(stat.S_IRUSR | stat.S_IWUSR)


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="a file without read permission")
def test_a_file_that_cannot_be_opened_or_kept_is_not_written_over(tmp_path, monkeypatch):
    from leafpeek import plugin as library
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\n")
    file.path.chmod(0)
    try:
        file.open()

        def refuse(source, target):
            raise PermissionError("not allowed")

        monkeypatch.setattr(library.os, "link", refuse)
        changed, problems = file.set("lookback_days", 4)
        assert changed == {"lookback_days": 4} and len(problems) == 1 and "it was not written" in problems[0]
        monkeypatch.undo()
        file.path.chmod(stat.S_IRUSR | stat.S_IWUSR)
        assert file.path.read_text(encoding="utf-8") == "lookback_days: 3\n" and not list(file.path.parent.glob("tester.broken-*"))
    finally:
        file.path.chmod(stat.S_IRUSR | stat.S_IWUSR)


def test_a_broken_file_is_kept_under_the_next_name_when_one_appears_before_the_move(tmp_path, monkeypatch):
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\nstarted: [\n")
    file.open()
    real, made = Path.exists, []

    def exists(self, *args, **kwargs):
        there = real(self, *args, **kwargs)
        if not there and ".broken-" in self.name and not made:  # another program makes the name just after it was found free
            self.write_text("other", encoding="utf-8")
            made.append(self)
        return there

    monkeypatch.setattr(Path, "exists", exists)
    changed, problems = file.set("lookback_days", 4)
    monkeypatch.undo()
    kept = made[0].with_name(f"{made[0].stem}-2.yaml")
    assert changed == {"lookback_days": 4} and problems == []
    assert made[0].read_text(encoding="utf-8") == "other" and kept.read_text(encoding="utf-8") == "lookback_days: 3\nstarted: [\n"
    assert on_disk(file)["lookback_days"] == 4


def test_a_broken_file_is_kept_without_os_link(tmp_path, monkeypatch):
    """As in a browser, whose Python has no `os.link`."""
    monkeypatch.delattr("os.link")
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\nstarted: [\n")
    file.open()
    assert file.set("lookback_days", 4) == ({"lookback_days": 4}, [])
    (kept,) = file.path.parent.glob("tester.broken-*.yaml")
    assert kept.read_text(encoding="utf-8") == "lookback_days: 3\nstarted: [\n" and on_disk(file)["lookback_days"] == 4


def test_a_broken_file_on_a_disk_without_hard_links_is_left_where_it_is_and_not_written_over(tmp_path, monkeypatch):
    from leafpeek import plugin as library
    file = plugin_file(tmp_path)
    write(file, "lookback_days: 3\nstarted: [\n")
    file.open()

    def link(source, target):  # FAT and exFAT cannot give a file two names
        raise OSError(errno.EPERM, "Operation not permitted")

    monkeypatch.setattr(library.os, "link", link)
    changed, problems = file.set("lookback_days", 4)
    monkeypatch.undo()
    assert changed == {"lookback_days": 4} and len(problems) == 1
    assert re.fullmatch(r"settings/plugins/tester\.yaml cannot be read, and could not be kept as "
                        r"tester\.broken-\d{8}-\d{6}\.yaml \(.*Operation not permitted\); it was not written", problems[0])
    assert file.path.read_text(encoding="utf-8") == "lookback_days: 3\nstarted: [\n"
    assert not list(file.path.parent.glob("tester.broken-*"))


def doubling(n, name):
    """YAML in which `name` is a list of 2**(n-1) letters made from n small lists."""
    return "x0: &l0 [a]\n" + "".join(f"x{i}: &l{i} [*l{i-1}, *l{i-1}]\n" for i in range(1, n)) + f"{name}: *l{n-1}\n"


def test_excerpt_cuts_a_long_value_and_never_fails():
    assert settings.excerpt("x" * 500) == '"' + "x" * 99 + "…"
    assert settings.excerpt(7) == "7" and settings.excerpt("red") == '"red"'
    itself = []
    itself.append(itself)
    assert settings.excerpt(itself).endswith("…")
    assert settings.excerpt({date(2026, 1, 1): 1}).endswith("…")  # JSON cannot name a mapping's entry with a date


def test_a_value_that_grows_when_written_gives_a_short_problem(tmp_path):
    """Each list holds the one before twice: 20 small lists make one of half a million letters, which was written in full."""
    file = plugin_file(tmp_path)
    write(file, doubling(20, "shown_rows"))
    problems = file.open()
    assert len(problems) == 1 and len(problems[0]) < 300, len(problems[0])
    assert "shown_rows must be a whole number" in problems[0]
    assert file.values["shown_rows"] == 7


def test_a_declaration_whose_default_grows_when_written_gives_a_short_problem():
    value = yaml.safe_load(doubling(20, "v"))["v"]
    found, problems = settings.declarations({"big": {"type": "integer", "default": value, "description": "d"}}, "tester")
    assert found == [] and len(problems) == 1 and len(problems[0]) < 300, len(problems[0])


def test_a_mapping_named_by_dates_gives_a_problem_not_an_error(tmp_path):
    file = plugin_file(tmp_path)
    write(file, "shown_rows: {2026-01-01: 1}\n")
    problems = file.open()
    assert len(problems) == 1 and "shown_rows" in problems[0]
    found, problems = settings.declarations({"d": {"type": "integer", "default": {date(2026, 1, 1): 1}, "description": "d"}}, "tester")
    assert found == [] and len(problems) == 1


def test_names_that_share_a_list_are_written_so_the_file_reads_back(tmp_path):
    """Each name that is not a setting was written by a call of its own, and each call numbers its anchors from &id001 again."""
    file = plugin_file(tmp_path)
    write(file, "a: &x [1]\nb: [*x, *x]\nc: [*x, *x]\n")
    file.open()  # every setting is missing, so the file is written
    found, why = settings.parse(file.path.read_bytes())
    assert why == ""
    assert {k: found[k] for k in "abc"} == {"a": [1], "b": [[1], [1]], "c": [[1], [1]]}


def test_a_setting_s_declaration_as_a_display_reads_it():
    """The view's additions, step 2: exactly seven keys, written as JSON; `local` is not sent."""
    for setting in settings.core_declarations()[0]:
        declaration = settings.declaration(setting)
        assert list(declaration) == ["name", "type", "default", "description", "minimum", "maximum", "restart"]
        json.dumps(declaration, allow_nan=False)
    delay = settings.core_setting("capture_delay")
    assert settings.declaration(delay) == {"name": "capture_delay", "type": "integer", "default": 0, "description": delay.description,
                                           "minimum": 0, "maximum": 30, "restart": False}
    assert settings.declaration(settings.core_setting("data_folder"))["minimum"] is None


# The values held but not written (`File.unsaved`) --------------------------------------------------------------------


def _fails(*_):
    raise PermissionError("held open by another program")


def test_a_failed_write_names_only_the_values_the_file_does_not_hold(tmp_path):
    file = plugin_file(tmp_path)
    file.open()
    assert file.unsaved == frozenset()
    file._replace = _fails
    file.set("lookback_days", 4)
    assert file.unsaved == {"lookback_days"}
    file.set("lookback_days", 7)  # what the file holds, though this write failed too
    assert file.unsaved == frozenset()
    file.set("lookback_days", 4)
    file._replace = os.replace
    file.set("lookback_days", 5)
    assert file.unsaved == frozenset()


def test_with_no_file_every_value_is_unsaved_until_the_player_s_own_file_is_taken_in(tmp_path):
    clock, file = Clock(), plugin_file(tmp_path, replace=_fails)
    file.open()
    assert file.unsaved == set(file.values)
    file.path.write_text("lookback_days: 3\n", encoding="utf-8")
    for _ in range(3):
        clock.now += 1
        file.check(clock())
    assert file.values["lookback_days"] == 3 and file.unsaved == frozenset()


def test_a_damaged_file_that_cannot_be_kept_as_a_copy_leaves_every_value_unsaved(tmp_path, monkeypatch):
    file = plugin_file(tmp_path)
    file.open()
    file.path.write_text("lookback_days: [\n", encoding="utf-8")
    monkeypatch.setattr("leafpeek.host.settings._move", _fails)
    _, problems = file.set("lookback_days", 4)
    assert "it was not written" in problems[0] and file.unsaved == set(file.values)
