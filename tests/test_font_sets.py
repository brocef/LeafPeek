"""Font sets (design section 9): overlays merged over the shared templates, every cache keyed by the set, readers that skip a
text their font cannot draw, and the tools that write a set's letters.

The tests write their own templates folder, a copy of the real one with overlays made here, and point the engine at it."""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import descriptions, gain_messages, minimap, shop, slots, status_bar
from leafpeek.engine import analysis, glyphs
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import Font, merged, overlay_for
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader
from leafpeek.tools import minimap_font
from test_status_bar import frame_with

REAL = glyphs.TEMPLATES


@pytest.fixture
def templates(tmp_path, monkeypatch):
    """A copy of the templates the engine reads instead of the real ones, and no cached font of either."""
    folder = tmp_path / "templates"
    shutil.copytree(REAL, folder, ignore=shutil.ignore_patterns("*.png"))
    monkeypatch.setattr(glyphs, "TEMPLATES", folder)
    monkeypatch.setattr(minimap, "TITLE_FONT", folder / "minimap.json")
    glyphs.clear_caches()
    yield folder
    glyphs.clear_caches()


def overlay(folder, name, content):
    (folder / "windows").mkdir(exist_ok=True)
    (folder / "windows" / f"{name}.json").write_text(json.dumps(content), encoding="utf-8", newline="\n")


@pytest.fixture
def windows():
    """Reading as if the picture came from Windows."""
    token = extend._FONT_SET.set("windows")
    yield
    extend._FONT_SET.reset(token)


def test_an_overlay_replaces_letters_and_leaves_some_out():
    shared = {"a": 1, "b": 2, "c": 3}
    assert merged(shared, {"letters": {"b": 20, "d": 4}, "left_out": ["c"]}) == {"a": 1, "b": 20, "d": 4}
    assert shared == {"a": 1, "b": 2, "c": 3}


def test_an_overlay_of_a_file_with_its_letters_under_a_key_replaces_its_other_keys_too():
    shared = {"letters": {"a": 1, "b": 2}, "letter_gaps": [1], "space_gaps": [4]}
    assert merged(shared, {"letters": {"a": 10}, "left_out": ["b"], "letter_gaps": [1, 2]}) == \
        {"letters": {"a": 10}, "letter_gaps": [1, 2], "space_gaps": [4]}


@pytest.mark.parametrize("left_out_missing", [False, True])
@pytest.mark.parametrize("shared, learned", [
    ({"a": 1, "b": 2, "c": 3}, {"a": 1, "b": 20, "d": 4}),
    ({"letters": {"a": 1, "b": 2}, "letter_gaps": [1], "space_gaps": [4]}, {"letters": {"a": 10, "c": 3}, "letter_gaps": [2], "space_gaps": [4]}),
])
def test_an_overlay_made_from_learned_letters_gives_them_back(shared, learned, left_out_missing):
    made = overlay_for(shared, learned, left_out_missing)
    letters = learned.get("letters", learned)
    assert set(made["letters"]) == {c for c, entry in letters.items() if shared.get("letters", shared).get(c) != entry}
    result = merged(shared, made)
    if left_out_missing:
        assert result == learned
    else:  # letters it does not have are kept from the shared file
        assert result.get("letters", result) == {**shared.get("letters", shared), **letters}


def test_load_gives_the_shared_font_or_the_overlaid_one(templates):
    d = {"rows": ["#"], "before": 0, "after": 0}
    overlay(templates, "names", {"letters": {"d": d}, "left_out": ["z"]})
    shared, windows = Font.load("names", "crossover"), Font.load("names", "windows")
    assert "z" in shared.glyphs and "z" not in windows.glyphs
    assert windows.glyphs["d"].ink.tolist() == [[True]] and shared.glyphs["d"].ink.shape != (1, 1)
    assert windows.glyphs["a"].ink.tolist() == shared.glyphs["a"].ink.tolist()


def test_a_correction_to_a_shared_letter_reaches_both_sets(templates):
    overlay(templates, "names", {"letters": {"d": {"rows": ["#"], "before": 0, "after": 0}}})
    stored = json.loads((templates / "names.json").read_text(encoding="utf-8"))
    stored["a"]["after"] += 1
    (templates / "names.json").write_text(json.dumps(stored), encoding="utf-8", newline="\n")
    assert Font.load("names", "crossover").glyphs["a"].after == Font.load("names", "windows").glyphs["a"].after == stored["a"]["after"]


def test_a_set_without_an_overlay_for_a_file_reads_the_shared_one(templates):
    assert not (templates / "windows" / "changes.json").exists()  # (bold12, the example before, has one since the bold12 item)
    assert Font.load("changes", "windows").glyphs.keys() == Font.load("changes", "crossover").glyphs.keys()


def test_an_unknown_font_set_is_refused(templates):
    with pytest.raises(ValueError):
        Font.load("names", "whisky")
    with pytest.raises(ValueError):
        analyse(frame_with("level-41").pixels, [status_bar.EXTENSION], font_set="whisky")


def test_load_uses_the_current_set_when_none_is_given(templates, windows):
    overlay(templates, "names", {"left_out": ["z"]})
    assert "z" not in Font.load("names").glyphs


def test_can_draw():
    font = Font.load("names", "crossover")
    assert font.can_draw("Bandit") and font.can_draw("Chief Bandit")
    assert not font.can_draw("Bandité") and not font.can_draw("") and not font.can_draw(" ")


def _flip(entry):
    """The same letter or digit with its first pixel changed."""
    rows = entry["rows"] if isinstance(entry, dict) else entry
    first = rows[0]
    changed = [("." if first[0] == "#" else "#") + first[1:], *rows[1:]]
    return {**entry, "rows": changed} if isinstance(entry, dict) else changed


@pytest.fixture
def changed(templates):
    """An overlay for every template file a font set may change, each changing one letter's first pixel."""
    for name in ("names", "numbers", "level", "bold12", "bold14", "changes", "requirements", "mesos", "counts", "minimap"):
        stored = json.loads((templates / f"{name}.json").read_text(encoding="utf-8"))
        letters = stored["letters"] if name == "minimap" else stored
        firsts = ("a", "0") if name == "names" else (sorted(letters)[0],)  # every reader of the names letters uses one of these
        overlay(templates, name, {"letters": {first: _flip(letters[first]) for first in firsts}})
    return templates


def _loaders():
    """What each loader of design section 1's table gives, made comparable."""
    def font(f):
        return {c: (g.ink.tobytes(), g.ink.shape, g.before, g.after) for c, g in f.glyphs.items()}

    def arrays(d):
        return {c: (a.tobytes(), a.shape) if isinstance(a, np.ndarray) else tuple((x.tobytes(), x.shape) for x in a) for c, a in d.items()}

    return {
        "status_bar._numbers": font(status_bar._numbers()), "status_bar._names": font(status_bar._names()),
        "status_bar._names_folded": font(status_bar._names_folded()), "status_bar._levels": arrays(status_bar._levels()),
        "gain_messages.font": font(gain_messages.font()), "gain_messages._digits": arrays(gain_messages._digits()),
        "gain_messages._layouts": tuple(layout.ink.tobytes() for layout in gain_messages._layouts()),
        "descriptions._bold(12)": font(descriptions._bold(12)), "descriptions._bold(14)": font(descriptions._bold(14)),
        "descriptions._changes": font(descriptions._changes()), "descriptions._digits": dict(descriptions._digits()),
        "shop.digits": font(shop.digits()), "slots._digits": arrays(slots._digits()),
        "minimap.title_font": {c: (a.tobytes(), a.shape) for c, a in minimap.title_font().letters.items()},
    }


def test_switching_the_set_reaches_every_loader(changed):
    shared = _loaders()
    token = extend._FONT_SET.set("windows")
    try:
        windows = _loaders()
    finally:
        extend._FONT_SET.reset(token)
    again = _loaders()
    assert again == shared
    assert [name for name in shared if shared[name] == windows[name]] == []


def test_the_text_caches_are_kept_apart_by_set(templates):
    d = Font.load("names", "crossover").glyphs["d"]
    ink = Font.load("names", "crossover").draw("dd", 30, start=shop.ROW_PEN)
    flipped = d.ink.copy()
    flipped[-1, 0] = not flipped[-1, 0]
    overlay(templates, "names", {"letters": {"d": {"rows": ["".join("#" if p else "." for p in row) for row in flipped],
                                                   "before": d.before, "after": d.after}}})
    raw = ink.tobytes()
    assert shop._text(raw, ink.shape[1]) == "dd"
    token = extend._FONT_SET.set("windows")
    try:
        assert shop._text(raw, ink.shape[1]) is None
        assert descriptions._texts(0, raw, ink.shape[1]) == ()
    finally:
        extend._FONT_SET.reset(token)
    assert shop._text(raw, ink.shape[1]) == "dd"
    assert descriptions._texts(0, raw, ink.shape[1]) == ("dd",)


@pytest.mark.parametrize("left_out", ["z", "d"])
def test_a_job_the_font_cannot_draw_is_skipped_and_the_others_still_read(templates, left_out, caplog):
    """Without a z, Wizard (tried before Bandit) cannot be drawn; without a d, Bandit itself cannot."""
    overlay(templates, "names", {"left_out": [left_out]})
    with caplog.at_level(logging.WARNING, "leafpeek"):
        readings = analyse(frame_with("level-41").pixels, [status_bar.EXTENSION], font_set="windows")
    assert readings["job"].value == ("Bandit" if left_out == "z" else None)
    assert readings["job"].reason in ("", "unreadable")
    assert not caplog.records


def test_a_gain_phrase_the_font_cannot_draw_is_left_out(templates, windows):
    overlay(templates, "names", {"left_out": ["v"]})  # "You received EXP (+" and "You have gained mesos (+" hold a v
    assert {layout.kind for layout in gain_messages._layouts()} == {"party_exp"}


def test_without_the_bracket_no_gain_line_is_read_and_nothing_fails(templates, windows):
    overlay(templates, "names", {"left_out": [")"]})
    line = np.zeros((gain_messages.ROWS, gain_messages.WIDTH, 3), np.uint8)
    assert gain_messages._layouts() == ()
    assert gain_messages._item(line) is None and gain_messages._unread(line) is False


def test_without_a_digit_no_gain_amount_is_read(templates, windows):
    overlay(templates, "names", {"left_out": ["7"]})
    assert "7" not in gain_messages._digits()


class _Whole(PanelDefinition):
    name = "whole"
    areas = {"all": AreaSpec(0, 0, 4, 4)}

    def locate(self, pixels):
        return PanelPlace(0, 0)


class _Failing(Reader):
    name, panel, area, produces = "failing", "whole", "all", ("broken",)

    def read(self, area):
        raise KeyError("z")


def test_a_reader_that_fails_is_logged_once(caplog, monkeypatch):
    monkeypatch.setattr(analysis, "_told", set())
    extension = Extension("failing", panels=[_Whole()], readers=[_Failing()])
    with caplog.at_level(logging.ERROR, "leafpeek"):
        for _ in range(3):
            assert analyse(np.zeros((8, 8, 3), np.uint8), [extension])["broken"].reason == "failed"
    assert [r.getMessage() for r in caplog.records] == \
        ["the reader failing failed (KeyError); its values are given as failed, and this is said once"]


def test_analyse_sets_the_font_set_only_while_it_reads():
    seen = []

    class Watching(Reader):
        name, panel, area, produces = "watching", "whole", "all", ("seen",)

        def read(self, area):
            seen.append(extend.font_set())
            return {}

    analyse(np.zeros((8, 8, 3), np.uint8), [Extension("watching", panels=[_Whole()], readers=[Watching()])], font_set="windows")
    assert seen == ["windows"] and extend.font_set() == "crossover"


def test_the_tools_refuse_on_windows_without_a_font_set(monkeypatch):
    from leafpeek import platform

    monkeypatch.setattr(platform, "here", lambda system=None: "windows")
    with pytest.raises(ValueError, match="--font-set"):
        glyphs.tool_font_set(None)
    assert glyphs.tool_font_set("windows") == "windows"
    monkeypatch.setattr(platform, "here", lambda system=None: "mac")
    assert glyphs.tool_font_set(None) == "crossover"
    with pytest.raises(ValueError):
        glyphs.tool_font_set("whisky")


def test_writing_a_sets_letters_leaves_the_shared_file_as_it_is(templates):
    before = (templates / "names.json").read_bytes()
    learned = json.loads(before)
    learned["d"] = {"rows": ["#"], "before": 0, "after": 0}
    del learned["z"]
    path = glyphs.write_letters("names", "windows", learned, left_out_missing=True)
    assert path == templates / "windows" / "names.json"
    assert (templates / "names.json").read_bytes() == before
    assert json.loads(path.read_text(encoding="utf-8")) == {"letters": {"d": learned["d"]}, "left_out": ["z"]}
    assert Font.load("names", "windows").glyphs.keys() == learned.keys()


def test_minimap_font_learns_another_set_from_nothing_but_its_own_overlay(templates):
    (templates / "windows" / "minimap.json").unlink(missing_ok=True)  # as before Windows' letters were first learned
    assert minimap_font.start("windows").letters == {}
    assert minimap_font.start("crossover").letters.keys() == minimap.title_font().letters.keys()
    learned = {"letters": {"A": ["#"]}, "letter_gaps": [1], "space_gaps": [4]}
    glyphs.write_letters("minimap", "windows", learned, left_out_missing=True)
    font = minimap_font.start("windows")
    assert font.letters.keys() == {"A"} and font.letter_gaps == {1} and font.space_gaps == {4}



def test_build_letters_refuses_the_windows_set_and_writes_nothing():
    """FreeType draws Windows' own Arial like the shared letters, so a windows overlay from it would only undo the shared J's
    correction by hand (decided 2026-12-13). The set is checked before Pillow is loaded, which the tests' environment lacks."""
    def state():
        return {p: p.stat().st_mtime_ns for p in REAL.rglob("*")}

    before = state()
    script = Path(__file__).parents[1] / "tools" / "build_letters.py"
    done = subprocess.run([sys.executable, str(script), "Arial.ttf", "Arial Bold.ttf", "--font-set", "windows"],
                          capture_output=True, encoding="utf-8", timeout=60)
    assert done.returncode == 1
    assert "does not write the windows letters" in done.stderr and "undo the shared J's correction" in done.stderr
    assert "nothing was written" in done.stderr
    assert state() == before



@pytest.mark.parametrize("by_path", [True, False])
def test_minimap_font_takes_a_range_only_at_the_end_so_that_a_windows_path_is_a_recording(tmp_path, monkeypatch, by_path):
    """On Windows a recording's path holds a drive letter's colon, which must not be taken for `RECORDING:FIRST-LAST`."""
    folder = tmp_path / "rec"
    (folder / "frames").mkdir(parents=True)
    for n in (1, 2, 3):
        (folder / "frames" / f"{n:06d}.png").write_bytes(b"")
    monkeypatch.setattr(minimap_font.data, "recording_path", lambda name: Path(name) if Path(name).is_absolute() else tmp_path / name)
    source = str(folder) if by_path else "rec"
    assert [p.stem for p in minimap_font.frames(source)] == ["000001", "000002", "000003"]
    assert [p.stem for p in minimap_font.frames(f"{source}:2-3")] == ["000002", "000003"]



def test_letters_are_written_with_plain_line_ends_on_every_computer(templates):
    """The letter files are kept in the repository, so a letter written on Windows must not end its lines with CR LF."""
    shared = json.loads((templates / "mesos.json").read_text(encoding="utf-8"))
    path = glyphs.write_letters("mesos", "windows", shared)
    assert b"\r" not in path.read_bytes()
