"""Plugins that run in the host's own Python (leafpeek/host/driven.py, SamePython): how they are loaded and end, what they say, and
what keeps two of them apart. Where both ways must be alike, a test runs as a program too; tests/test_plugins.py runs most of its own
tests both ways. The small plugins are written into the test's folder."""

from __future__ import annotations

import gc
import sys

import pytest

import waiting
from leafpeek import plugin as library
from leafpeek.engine.subscriptions import Subscriptions
from leafpeek.host import plugins as bridge
from leafpeek.host.driven import SamePython
from test_plugins import STATE, later, log_of, until

WAYS = pytest.mark.parametrize("way", [None, SamePython], ids=["program", "same python"])
START = """
import sys
from pathlib import Path
from leafpeek.plugin import Button, Plugin, Row
plugin = Plugin()

def note(name, text="x"):
    with open(plugin.data_folder / name, "a", encoding="utf-8") as file:
        file.write(text + "\\n")
"""


@pytest.fixture
def make(tmp_path):
    """Makes plugins from their main files' text (or from several files, by name) and gives them to a bridge of the way asked for."""
    started = []

    def make(way=SamePython, events=(), command="[python, main.py]", **files):
        manifests = []
        for name, text in files.items():
            folder = tmp_path / "plugins" / name
            folder.mkdir(parents=True)
            (folder / "plugin.yaml").write_text(f"title: {name}\ncommand: {command}\nevents: [{', '.join(events)}]\n", encoding="utf-8")
            for file, content in (text if isinstance(text, dict) else {"main.py": text}).items():
                (folder / file).write_text(content, encoding="utf-8")
            manifests.append(bridge.Manifest.read(folder))
        subscriptions = Subscriptions()
        plugins = bridge.Plugins(manifests, tmp_path, subscriptions.subscribe, logs=tmp_path / "logs" / "plugins", run=way)
        plugins.events = subscriptions
        started.append(plugins)
        return plugins

    yield make
    for plugins in started:
        plugins.close()


def noted(tmp_path, plugin, name):
    """How many times the plugin noted this in its data folder."""
    path = tmp_path / plugin / name
    return len(path.read_text(encoding="utf-8").splitlines()) if path.exists() else 0


def said(tmp_path, name):
    """Its log without the times, and without the lines of a traceback between its first and its last."""
    lines = [line[len("2026-12-08 14:03:12.345 -0500 "):] for line in log_of(tmp_path, name).splitlines()]
    return [line for line in lines if not line.startswith("|  ") and line != "| Traceback (most recent call last):"]


def crashed_in_log(tmp_path, name):
    waiting.until(lambda: "starting it again" in log_of(tmp_path, name), 10, "LeafPeek's lines about the crash are in the plugin's log"
                  " (a thread writes them when the plugin is a program)")


# Loading and ending.

@WAYS
def test_on_end_runs_once_when_turned_off_and_at_the_end_and_not_after_a_crash(make, tmp_path, way):
    """Criterion 3."""
    plugins = make(way, ends=START + "plugin.on_start(lambda: note('starts'))\nplugin.on_end(lambda: note('ends'))\n"
                                     "plugin.on_click(lambda id: sys.exit(4))\nplugin.run()\n")
    ends, now = plugins.all[0], later()
    until(plugins, lambda: noted(tmp_path, "ends", "starts") == 1, now=now)
    ends.turn(False)
    waiting.until(lambda: noted(tmp_path, "ends", "ends") == 1, 10, "the plugin turned off has saved")
    ends.turn(True)
    until(plugins, lambda: noted(tmp_path, "ends", "starts") == 2, now=now)
    ends.click("crash")
    until(plugins, lambda: ends.problem, now=now)
    assert ends.problem == "ends stopped"
    until(plugins, lambda: noted(tmp_path, "ends", "starts") == 3, now=now)  # started again
    assert noted(tmp_path, "ends", "ends") == 1
    plugins.close()
    assert noted(tmp_path, "ends", "ends") == 2


@WAYS
@pytest.mark.parametrize("last, told, code", [
    ("raise RuntimeError('on purpose')", ["| RuntimeError: on purpose"], 1), ("sys.exit(3)", [], 3), ("sys.exit()", [], 0),
    ("sys.exit('the reason, in words')", ["| the reason, in words"], 1), ("sys.stderr.write('half a line')\nsys.exit(2)", ["| half a line"], 2)])
def test_an_end_is_told_in_the_same_words_both_ways(make, tmp_path, way, last, told, code):
    plugins = make(way, says=f"import sys\nprint('first', file=sys.stderr)\n{last}\n")
    until(plugins, lambda: plugins.all[0].problem)
    crashed_in_log(tmp_path, "says")
    started, *rest = said(tmp_path, "says")
    assert started.startswith("LeafPeek: started")
    assert rest == ["| first", *told, f"LeafPeek: crashed: stopped with exit code {code}", "LeafPeek: starting it again in 1 seconds"]
    assert plugins.all[0].problem == "says stopped"


def test_a_file_that_never_runs_a_plugin_has_stopped_and_its_log_says_why(make, tmp_path):
    plugins = make(idle=START)
    plugins.step(1.0, STATE)
    assert not plugins.all[0]._process.running and plugins.all[0]._process.output_ended.is_set()
    plugins.step(2.0, STATE)
    assert plugins.all[0].problem == "idle stopped"
    assert "LeafPeek: crashed: stopped with exit code 0, since main.py never called Plugin.run()" in log_of(tmp_path, "idle")


@pytest.mark.parametrize("command", ["[node, main.js]", "[python, -m, thing]", "[python, main]", "[python]"])
def test_only_a_python_file_can_run_here(make, tmp_path, command):
    """Before anything of the plugin runs, so its log does not say that it started."""
    plugins = make(command=command, other="raise SystemExit")
    plugins.step(1.0, STATE)
    assert plugins.all[0].problem.startswith("other could not start: ") and "[python, <file>.py]" in plugins.all[0].problem
    assert "started" not in log_of(tmp_path, "other")


def test_the_handover_is_put_back_after_an_error_and_a_second_one_is_refused(make, tmp_path, monkeypatch):
    def before(plugin):
        raise AssertionError("the plugin was handed to somebody else")

    monkeypatch.setattr(library, "_take", before)
    plugins = make(fails=START + "raise ValueError('before')\n", late=START + "plugin.run()\nraise ValueError('after')\n",
                   twice=START + "plugin.run()\nPlugin().run()\n", fine=START + "plugin.on_start(lambda: note('starts'))\nplugin.run()\n")
    plugins.step(1.0, STATE)
    assert library._take is before
    plugins.step(2.0, STATE)
    assert [p.problem for p in plugins.all] == ["fails stopped", "late stopped", "twice stopped", ""] and noted(tmp_path, "fine", "starts") == 1
    assert "ValueError: before" in log_of(tmp_path, "fails") and "ValueError: after" in log_of(tmp_path, "late")
    assert "RuntimeError: Plugin.run() was called a second time" in log_of(tmp_path, "twice")


def test_code_after_run_runs_at_the_start(make, tmp_path):
    """A stated limit of this way (docs/plugins.md): as a program, that line runs at the end."""
    plugins = make(after=START + "plugin.on_end(lambda: note('ends'))\nplugin.run()\nplugin.data_folder = Path(__file__).parent\nnote('after')\n")
    plugins.step(1.0, STATE)
    assert (tmp_path / "plugins" / "after" / "after").exists() and not noted(tmp_path, "after", "ends")
    plugins.close()
    assert noted(tmp_path, "after", "ends") == 1


# What keeps two plugins apart.

def test_two_main_files_have_names_of_their_own_and_a_new_run_begins_with_nothing(make, tmp_path):
    source = START + "runs = []\ndef started():\n    runs.append(NAME)\n    note('runs', ' '.join(runs))\nplugin.on_start(started)\nplugin.run()\n"
    main = sys.modules["__main__"]
    plugins = make(one=source.replace("NAME", "'one'"), two=source.replace("NAME", "'two'"))
    plugins.step(1.0, STATE)
    plugins.all[0].turn(False)
    plugins.all[0].turn(True)
    plugins.step(2.0, STATE)
    assert [(tmp_path / name / "runs").read_text(encoding="utf-8") for name in ("one", "two")] == ["one\none\n", "two\n"]
    assert sys.modules["__main__"] is main


def test_a_file_beside_the_main_one_cannot_be_imported(make, tmp_path):
    files = {"main.py": START + "import helper\nplugin.run()\n", "helper.py": "name = 'beside'\n"}
    plugins = make(one=files, two=files)
    path = list(sys.path)
    plugins.step(1.0, STATE)
    plugins.step(2.0, STATE)
    for plugin in plugins.all:
        assert plugin.problem == f"{plugin.manifest.name} stopped"
        assert "ModuleNotFoundError: No module named 'helper'" in log_of(tmp_path, plugin.manifest.name)
        assert "crashed: stopped with exit code 1" in log_of(tmp_path, plugin.manifest.name)
    assert "helper" not in sys.modules and sys.path == path


def test_standard_input_is_empty_while_a_plugin_s_code_runs(make, tmp_path):
    own = sys.stdin
    plugins = make(reads=START + "first = sys.stdin.read()\nplugin.on_start(lambda: note('read', repr(first + sys.stdin.read() + ''.join(sys.stdin))))\nplugin.run()\n")
    plugins.step(1.0, STATE)
    assert (tmp_path / "reads" / "read").read_text(encoding="utf-8") == "''\n" and sys.stdin is own


def test_standard_output_and_error_are_put_back_also_after_an_error(make, tmp_path, capsys):
    own = sys.stdout, sys.stderr
    plugins = make(one=START + "print('one, out')\nplugin.run()\n", two="import sys\nprint('two, err', file=sys.stderr)\nraise RuntimeError('on purpose')\n")
    plugins.step(1.0, STATE)
    assert (sys.stdout, sys.stderr) == own
    print("the owner's")
    assert "| one, out" in log_of(tmp_path, "one") and "two" not in log_of(tmp_path, "one")
    assert "| two, err" in log_of(tmp_path, "two") and "one" not in log_of(tmp_path, "two")
    assert capsys.readouterr().out == "the owner's\n"


LOCKED = """
import sqlite3
def write(folder):
    global database
    database = sqlite3.connect(folder / "a.db", timeout=0, isolation_level=None)
    database.execute("create table if not exists t (x)")
    database.execute("begin immediate")
    database.execute("insert into t values (1)")
"""


@pytest.fixture
def no_chance_cleaning():
    """Python's own cleaning, which comes at moments of its choosing, is off: only what the host does counts."""
    gc.disable()
    yield
    gc.enable()


def test_a_crash_inside_a_transaction_does_not_lock_the_next_run_out(make, tmp_path, no_chance_cleaning):
    """Criterion 6."""
    plugins = make(keeps=START + LOCKED + "def started():\n    write(plugin.data_folder)\n    note('wrote')\nplugin.on_start(started)\n"
                                          "def clicked(id):\n    raise SystemExit(1)\nplugin.on_click(clicked)\nplugin.run()\n")
    now = later()
    plugins.step(now(), STATE)
    plugins.all[0].click("crash")
    until(plugins, lambda: noted(tmp_path, "keeps", "wrote") == 2, now=now)
    assert "locked" not in log_of(tmp_path, "keeps")


@pytest.mark.parametrize("failure", ["raise RuntimeError('on purpose')", "sys.exit()", "pass"], ids=["an error", "sys.exit", "no Plugin.run()"])
def test_a_file_that_fails_inside_a_transaction_does_not_lock_the_next_run_out(make, tmp_path, no_chance_cleaning, failure):
    """Criterion 6, for a run that never came to be: its connection hangs on names that point at each other, and on the error."""
    plugins = make(keeps=START + LOCKED + f"here = Path(__file__).parent\nwrite(here)\nif not (here / 'again').exists():\n    (here / 'again').touch()\n    {failure}\n"
                                          "else:\n    plugin.on_start(lambda: note('wrote'))\n    plugin.run()\n")
    until(plugins, lambda: noted(tmp_path, "keeps", "wrote") == 1, now=later())
    assert "locked" not in log_of(tmp_path, "keeps")
