"""Plugins that run in the host's own Python (leafpeek/host/driven.py, SamePython): how they are loaded and end, what they say, and
what keeps two of them apart. Where both ways must be alike, a test runs as a program too; tests/test_plugins.py runs most of its own
tests both ways. The small plugins are written into the test's folder."""

from __future__ import annotations

import contextlib
import gc
import io
import logging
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

    def make(way=SamePython, events=(), command="[python, main.py]", settings=lambda name: {}, **files):
        manifests = []
        for name, text in files.items():
            folder = tmp_path / "plugins" / name
            folder.mkdir(parents=True)
            (folder / "plugin.yaml").write_text(f"title: {name}\ncommand: {command}\nevents: [{', '.join(events)}]\n", encoding="utf-8")
            for file, content in (text if isinstance(text, dict) else {"main.py": text}).items():
                (folder / file).write_text(content, encoding="utf-8")
            manifests.append(bridge.Manifest.read(folder))
        subscriptions = Subscriptions()
        plugins = bridge.Plugins(manifests, tmp_path, subscriptions.subscribe, settings, logs=tmp_path / "logs" / "plugins", run=way)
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
    ("raise RuntimeError('on purpose')", ["| RuntimeError: on purpose"], 1), ("sys.exit(3)", [], 3), ("sys.exit()", [], 0), ("sys.exit(True)", [], 1),
    ("sys.exit('the reason, in words')", ["| the reason, in words"], 1), ("sys.stderr.write('half a line')\nsys.exit(2)", ["| half a line"], 2)])
def test_an_end_is_told_in_the_same_words_both_ways(make, tmp_path, way, last, told, code):
    plugins = make(way, says=f"import sys\nprint('first', file=sys.stderr)\n{last}\n")
    until(plugins, lambda: plugins.all[0].problem)
    crashed_in_log(tmp_path, "says")
    started, *rest = said(tmp_path, "says")
    assert started.startswith("LeafPeek: started")
    assert rest == ["| first", *told, f"LeafPeek: crashed: stopped with exit code {code}", "LeafPeek: starting it again in 1 seconds"]
    assert plugins.all[0].problem == "says stopped"


@WAYS
@pytest.mark.parametrize("last", ["sys.exit(plugin.run())", "plugin.run()\nsys.exit(0)"])
def test_a_file_may_end_with_an_exit_without_a_fault(make, tmp_path, way, last):
    """A program comes to that exit when the plugin is over. Here it comes at once, and the plugin goes on until its real end."""
    plugins = make(way, leaves=START + f"plugin.on_end(lambda: note('ends'))\nplugin.draw(lambda state: [Row('here')])\n{last}\n")
    until(plugins, lambda: panel(plugins.all[0]) == ["here"])
    assert not plugins.all[0].problem and not noted(tmp_path, "leaves", "ends")
    plugins.close()
    assert noted(tmp_path, "leaves", "ends") == 1


def test_any_other_exit_after_run_ends_the_run_with_the_number_as_it_was_given(make, tmp_path):
    """The numbers of a program are what its system keeps of them: 255 and 44 for these two on a Mac (docs/plugins.md)."""
    plugins = make(less=START + "plugin.run()\nsys.exit(-1)\n", more=START + "plugin.run()\nsys.exit(300)\n")
    plugins.step(1.0, STATE)
    plugins.step(2.0, STATE)
    assert "LeafPeek: crashed: stopped with exit code -1" in said(tmp_path, "less")
    assert "LeafPeek: crashed: stopped with exit code 300" in said(tmp_path, "more")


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


def test_what_was_replaced_is_put_back_also_after_ctrl_c(make):
    """Ctrl+C is no error of the plugin, so it is passed on."""
    root = logging.getLogger()
    now = lambda: (sys.stdin, sys.stdout, sys.stderr, root.level, root.handlers, list(root.handlers))  # noqa: E731
    plugins = make(stops=START + "import logging\nlogging.basicConfig(level='DEBUG')\ndef clicked(id):\n    raise KeyboardInterrupt\nplugin.on_click(clicked)\nplugin.run()\n")
    plugins.step(1.0, STATE)
    before = now()
    with pytest.raises(KeyboardInterrupt):
        plugins.all[0].click("x")
    assert now() == before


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


@pytest.mark.parametrize("held", ["", "\n    import logging\n    handler = logging.NullHandler()\n    handler.database = database\n    logging.getLogger().addHandler(handler)"],
                         ids=["by its own names", "by its logging handler"])
def test_a_crash_inside_a_transaction_does_not_lock_the_next_run_out(make, tmp_path, no_chance_cleaning, held):
    """Criterion 6."""
    plugins = make(keeps=START + LOCKED + f"def started():\n    write(plugin.data_folder)\n    note('wrote'){held}\nplugin.on_start(started)\n"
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


# Messages, drawings and what a plugin says.

def panel(plugin):
    return [piece.get("button", piece.get("text")) for part in plugin.drawing.panel for piece in part["pieces"]]


DRAWS = START + """clicks = []
@plugin.draw
def draw(state):
    return [Row(f"{state.time} {len(clicks)}", Button("More", lambda: clicks.append(1)))]
plugin.run()
"""


def test_each_step_s_last_drawing_is_shown_also_when_the_limits_are_not_renewed(make):
    """A program's drawings wait for the host's next renewal of its limits. Here the last drawing of a step is always checked in it."""
    plugins = make(draws=DRAWS)
    draws = plugins.all[0]
    for number in range(5):
        draws.click("More")
        draws.click("More")
        plugins.step(1.0, {**STATE, "time": float(number)})  # the bridge's own clock stands still, so no share of it is ever free
        assert panel(draws) == [f"{float(number)} {2 * number}", "More"]
        assert draws._process.settled and draws._process._box is None
        draws._process.work = 1.0
    assert draws._process.renewals == 1


def test_a_plugin_cannot_change_the_host_s_values_or_the_next_plugin_s(make):
    source = START + """
@plugin.on("exp_received")
def gained(event):
    event.data["seen"].append(NAME)
@plugin.draw
def draw(state):
    shop = state.values["shop"].value
    shop["rows"].append(NAME)
    return [Row(str(shop["rows"]))]
plugin.run()
"""
    from leafpeek.engine.state import Event
    plugins = make(events=["exp_received"], one=source.replace("NAME", "'one'"), two=source.replace("NAME", "'two'"))
    state = {**STATE, "values": {"shop": {"value": {"rows": ("Opal",)}, "read_at": 1.0, "visible": True}}}
    event = Event("exp_received", 1, 1.0, 1, {"seen": []})
    for number in (1.0, 2.0):
        plugins.events.publish([event])
        plugins.step(number, state)
        assert [panel(p) for p in plugins.all] == [["['Opal', 'one']"], ["['Opal', 'two']"]]  # a tuple is a list, as for a program
    assert state["values"]["shop"]["value"]["rows"] == ("Opal",) and event.data == {"seen": []}


def test_a_message_reaches_the_plugin_as_a_copy_of_its_own(make, tmp_path):
    """Through JSON, as for a program: a list in a message is not the host's, and a tuple is a list."""
    own = {"names": ["Opal"], "pair": (1, 2)}
    plugins = make(settings=lambda name: own, changes=START + """
def add(*_):
    note("got", repr(dict(plugin.settings)))
    plugin.settings["names"].append("the plugin's")
plugin.on_start(add)
plugin.on_settings(add)
plugin.run()
""")
    plugins.step(1.0, STATE)
    plugins.all[0].configure()
    assert own == {"names": ["Opal"], "pair": (1, 2)}
    assert (tmp_path / "changes" / "got").read_text(encoding="utf-8") == "{'names': ['Opal'], 'pair': [1, 2]}\n" * 2


@WAYS
def test_what_cannot_be_written_as_json_ends_the_run(make, tmp_path, way):
    plugins = make(way, odd=START + "plugin.data(lambda: {1, 2})\nplugin.run()\n")
    until(plugins, lambda: plugins.all[0].problem)
    crashed_in_log(tmp_path, "odd")
    assert "| TypeError: Object of type set is not JSON serializable" in said(tmp_path, "odd")
    assert "LeafPeek: crashed: stopped with exit code 1" in said(tmp_path, "odd")


@WAYS
def test_a_drawing_that_is_too_long_or_wrong_is_refused_both_ways(make, way):
    """The same checks, and the same words."""
    plugins = make(way, long=START + "plugin.data(lambda: 'x' * 1_100_000)\nplugin.run()\n", many=START + "plugin.data(lambda: 'x' * 300_000)\nplugin.run()\n")
    until(plugins, lambda: all(p.refused for p in plugins.all))
    assert "the drawing was too long" in plugins.all[0].shown_problem and "too much data" in plugins.all[1].shown_problem


def test_an_error_in_one_plugin_does_not_reach_the_next(make, tmp_path):
    plugins = make(bad=START + "@plugin.draw\ndef draw(state):\n    raise SystemExit(5)\nplugin.run()\n", good=DRAWS)
    plugins.step(1.0, STATE)
    plugins.step(2.0, STATE)
    assert plugins.all[0].problem == "bad stopped" and panel(plugins.all[1])[1] == "More" and not plugins.all[1].problem


# Python's logging, and logs that cannot be written.

LOGS = START + """import logging
logging.basicConfig(level="INFO")
logging.info("NAME begins")
plugin.on_click(lambda id: sys.exit(1) if id == "crash" else logging.getLogger("own").warning("NAME clicked"))
plugin.run()
"""


def test_two_plugins_that_use_logging_each_get_their_own_lines_only(make, tmp_path, monkeypatch):
    """`basicConfig` does nothing when the root logger has a handler, so the first plugin's would take the lines of both, and LeafPeek's."""
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", [])  # as in a program that set up no logging: pytest puts its own on just before each test
    monkeypatch.setattr(root, "level", root.level)
    plugins = make(one=LOGS.replace("NAME", "one"), two=LOGS.replace("NAME", "two"))
    one, two = plugins.all
    plugins.step(1.0, STATE)
    two.click("x")
    root.warning("the owner's own line")
    one.click("crash")
    plugins.step(2.0, STATE)
    two.click("x")
    plugins.step(4.0, STATE)  # the first one runs again
    one.click("x")
    assert [line for line in said(tmp_path, "one") if line.startswith("|")] == ["| INFO:root:one begins", "| INFO:root:one begins", "| WARNING:own:one clicked"]
    assert [line for line in said(tmp_path, "two") if line.startswith("|")] == ["| INFO:root:two begins", *["| WARNING:own:two clicked"] * 2]
    assert root.handlers == []


class Kept(logging.StreamHandler):
    """A handler of the program that drives the host, as `basicConfig` puts one on the root logger."""

    def __init__(self):
        super().__init__(io.StringIO())
        self.closed = 0

    def close(self):
        self.closed += 1
        super().close()

    def lines(self):
        """What it was given, without LeafPeek's own lines about its plugins."""
        return [line for line in self.stream.getvalue().splitlines() if not line.startswith("the plugin ")]


@contextlib.contextmanager
def an_owner_with_logging():
    """The logging of a program that drives the host. Used inside a test, since pytest puts its own handlers on just before it."""
    root, owner = logging.getLogger(), Kept()
    before = root.handlers, root.level
    root.handlers = [owner]
    root.setLevel("INFO")
    try:
        yield owner
    finally:
        root.handlers = before[0]
        root.setLevel(before[1])


def test_each_plugin_has_a_log_level_of_its_own(make, tmp_path):
    """The level belongs to the root logger too: the second plugin's would hide the first one's lines, and the first one's change the owner's."""
    source = START + "import logging\nlogging.basicConfig(level='LEVEL')\n" \
                     "plugin.on_click(lambda id: [logging.getLogger('own').log(level, 'level %s', level) for level in (10, 30, 40)])\nplugin.run()\n"
    plugins = make(all=source.replace("LEVEL", "DEBUG"), errors=source.replace("LEVEL", "ERROR"), none=source.replace("logging.basicConfig(level='LEVEL')", ""))
    with an_owner_with_logging() as owner:
        plugins.step(1.0, STATE)
        for plugin in plugins.all:
            plugin.click("x")
        assert logging.getLogger().level == logging.INFO and owner.lines() == []
    theirs = {p.manifest.name: [line for line in said(tmp_path, p.manifest.name) if line.startswith("|")] for p in plugins.all}
    assert theirs == {"all": ["| DEBUG:own:level 10", "| WARNING:own:level 30", "| ERROR:own:level 40"], "errors": ["| ERROR:own:level 40"],
                      "none": ["| level 30", "| level 40"]}  # as Python tells warnings where nothing is set up


def test_a_plugin_that_sets_up_logging_by_force_leaves_the_owner_s_as_it_was(make, tmp_path):
    """`force=True` removes and closes every handler it finds, so the owner's must not be there while the plugin's code runs."""
    plugins = make(forces=START + "import logging\nlogging.basicConfig(level='INFO', force=True)\nplugin.on_click(lambda id: logging.info('clicked'))\nplugin.run()\n",
                   asks=LOGS.replace("NAME", "it"))
    with an_owner_with_logging() as owner:
        plugins.step(1.0, STATE)
        plugins.all[0].click("x")
        logging.getLogger("owner").info("the owner's own line")
        plugins.close()
        assert logging.getLogger().handlers == [owner] and not owner.closed and owner.lines() == ["the owner's own line"]
    assert "| INFO:root:clicked" in said(tmp_path, "forces") and "| INFO:root:it begins" in said(tmp_path, "asks")


PRINTS = START + "print('it begins')\nplugin.on_click(print)\nplugin.run()\n"


@pytest.mark.parametrize("source", [PRINTS, LOGS.replace("NAME", "it")], ids=["print", "logging"])
def test_a_log_that_cannot_be_written_is_told_once_on_the_real_standard_error(tmp_path, source):
    """In a program of its own with a time limit, since a fault here is a host that stands still for ever: the line saying that the log
    fails must not come back to the plugin's output, and so to the lock it was written under."""
    import subprocess
    folder = tmp_path / "plugins" / "says"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: says\ncommand: [python, main.py]\n", encoding="utf-8")
    (folder / "main.py").write_text(source, encoding="utf-8")
    (tmp_path / "logs").write_text("a file where the logs' folder should be", encoding="utf-8")
    owner = f"""
from pathlib import Path
from leafpeek.engine.subscriptions import Subscriptions
from leafpeek.host import plugins as bridge
from leafpeek.host.driven import SamePython
here = Path({str(tmp_path)!r})
plugins = bridge.Plugins([bridge.Manifest.read(here / "plugins" / "says")], here / "data", Subscriptions().subscribe, run=SamePython)
from leafpeek.host.logs import LogFile
plugins.all[0]._log = LogFile(here / "logs" / "says.log", 10, 1, plain=True)
plugins.all[0]._say = lambda *lines, after=None: None  # so that the first line to fail is the plugin's own
plugins.step(1.0, {STATE!r})
plugins.all[0].click("x")
print(plugins.all[0]._process.running)
plugins.close()
"""
    done = subprocess.run([sys.executable, "-c", owner], capture_output=True, text=True, encoding="utf-8", timeout=20)
    assert done.stdout == "True\n", done.stderr
    assert done.stderr.count("says.log cannot be written") == 1 and "it begins" not in done.stderr


def test_leafpeek_s_own_warnings_in_a_plugin_s_code_are_in_its_log_and_the_core_s(make, tmp_path):
    from leafpeek.host import logs
    core = logs.LogFile(tmp_path / "core.log", 100, 1)
    detach = logs.attach(core)
    try:
        plugins = make(warns=START + "import logging\nplugin.on_start(lambda: logging.getLogger('leafpeek').warning('from a helper'))\nplugin.run()\n")
        plugins.step(1.0, STATE)
    finally:
        detach()
    assert "| from a helper" in log_of(tmp_path, "warns") and "from a helper" in (tmp_path / "core.log").read_text(encoding="utf-8")
