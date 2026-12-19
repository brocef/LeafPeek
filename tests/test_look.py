"""The shared look: one file of colours, type, spacing and corners (leafpeek/look, docs/look.md)."""

from __future__ import annotations

import copy
import json
import re
import tomllib
import xml.etree.ElementTree as ElementTree
from pathlib import Path

import pytest

from leafpeek import look
from leafpeek.look import build

REPOSITORY = Path(__file__).resolve().parents[1]
FOLDER = REPOSITORY / "leafpeek" / "look"
COMMAND = "python -m leafpeek.look.build"
DATA = json.loads((FOLDER / "look.json").read_text(encoding="utf-8"))

# The approved values (spec, "The values"). Changing the look means changing these too, on purpose.
COLOURS = {"canopy": "#17211E", "understory": "#1F2C28", "bark": "#34463F", "vellum": "#ECE7D8", "lichen": "#A8B3A5",
           "moss": "#6E7C72", "lantern": "#9FB7FF", "loam": "#121A17"}
TONES = {"good": ("#7FD68A", "✓", "▼"), "bad": ("#FF7A66", "✕", "▲"), "warning": ("#F2C14E", "!", None),
         "unknown": ("#97A09A", "?", None), "remembered": ("#C9A6F5", None, None), "info": ("#9FB7FF", None, None),
         "neutral": ("#ECE7D8", None, None)}
STRENGTHS = {("good", 1): ("#3E6A47", "#ECE7D8"), ("good", 2): ("#5EA56A", "#17211E"), ("good", 3): ("#7FD68A", "#17211E"),
             ("bad", 1): ("#7A4038", "#ECE7D8"), ("bad", 2): ("#C56F61", "#17211E"), ("bad", 3): ("#FF7A66", "#17211E")}
WITH_OPACITY = {"glass": ((23, 33, 30), 0.9), "line-soft": ((52, 70, 63), 0.55), "chip-ring": ((23, 33, 30), 0.55),
                "danger-edge": ((255, 122, 102), 0.45), "band": ((159, 183, 255), 0.22)}
STEPS = {  # overlay size, overlay line, weight
    "caption": (10, 14, 500), "small": (11, 14, 400), "body": (12, 16, 400), "label": (12, 16, 600), "chip": (11, 15, 650),
    "title": (14, 18, 650), "figure": (18, 22, 650), "mono": (11.5, 15, 400)}
CORNERS = {"surface": (10, 2), "button": (6, 2), "chip": (5, 1), "mark": (9, 1)}

# Declarations written out by hand, not by the generator, so that a wrong unit or mapping in it fails (spec test 7).
DECLARATIONS = [
    "--canopy: #17211E;", "--loam: #121A17;", "--lantern: #9FB7FF;", "--info: #9FB7FF;", "--neutral: #ECE7D8;",
    "--good: #7FD68A;", "--good-chip: #7FD68A;", "--good-chip-text: #17211E;", "--neutral-chip: #A8B3A5;",
    "--good-1: #3E6A47;", "--good-1-text: #ECE7D8;", "--good-2: #5EA56A;", "--good-3: #7FD68A;", "--bad-2: #C56F61;",
    "--bad-2-text: #17211E;", "--bad-3-text: #17211E;",
    "--glass: rgba(23, 33, 30, 0.9);", "--line-soft: rgba(52, 70, 63, 0.55);", "--chip-ring: rgba(23, 33, 30, 0.55);",
    "--danger-edge: rgba(255, 122, 102, 0.45);", "--band: rgba(159, 183, 255, 0.22);", "--dimmed: 0.4;",
    "--leaf: 10px 2px 10px 2px;", "--leaf-btn: 6px 2px 6px 2px;", "--leaf-chip: 5px 1px 5px 1px;", "--leaf-mark: 9px 1px 9px 1px;",
    "--s1: 2px;", "--s4: 8px;", "--s8: 32px;",
    '--face: system-ui, -apple-system, "Segoe UI", sans-serif;', '--mono: ui-monospace, "SF Mono", Consolas, monospace;',
    "--type-caption-size: 12px;", "--type-caption-weight: 500;", "--type-caption-line: 1.45;", "--type-caption-tracking: 0;",
    "--type-chip-size: 12px;", "--type-chip-weight: 650;", "--type-chip-line: 1;",
    "--type-figure-size: 28px;", "--type-figure-weight: 650;", "--type-figure-line: 1.15;", "--type-figure-tracking: -0.015em;",
    "--type-display-size: 30px;", "--type-display-weight: 700;", "--type-display-line: 1.1;", "--type-display-tracking: -0.02em;",
    "--border: 1px;", "--outline-1: 1px;", "--outline-2: 2px;", "--focus-width: 2px;", "--focus-offset: 2px;",
]

# Whole lines of docs/look.md's tables, written out by hand for the same reason: a generator that swaps two columns or takes a
# value from the wrong row fails here, even after it has been run.
TABLE_ROWS = [
    "| body | 12 / 16 | 14 / 1.45 | 400 | 0 | system | rows, cells |",
    "| mono | 11.5 / 15 | 13 / 1.45 | 400 | 0 | mono | old rows, raw identifiers |",
    "| display | none (web only) | 30 / 1.1 | 700 | −0.02em | system | a page's main heading |",
    "| `good` | `#3E6A47`, `#ECE7D8` text | `#5EA56A`, `#17211E` text | `#7FD68A`, `#17211E` text |",
    "| `bad` | `#FF7A66` | ✕ or ▲ for a price | `#FF7A66` | canopy (`#17211E`) | failed; a bad deal; a problem |",
    "| chip | 5 / 1 | `--leaf-chip` | chips |",
    "| hit-target | 20 | none | the smallest thing to click on the overlay, whatever the text size |",
]


def _luminance(hex_colour: str) -> float:
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    """WCAG's contrast ratio."""
    light, dark = sorted((_luminance(one), _luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# Spec test 1: nothing generated drifts from look.json

@pytest.mark.parametrize("name, written", [("look.css", lambda: build.css_text(DATA)), ("mark.svg", lambda: build.mark_text(DATA))])
def test_each_generated_file_is_what_the_command_writes(name, written):
    assert (FOLDER / name).read_text(encoding="utf-8") == written(), f"{name} is out of date: run `{COMMAND}`"


def test_the_tables_in_docs_look_md_are_what_the_command_writes():
    document = (REPOSITORY / "docs" / "look.md").read_text(encoding="utf-8")
    assert build.with_tables(document, build.tables_text(DATA)) == document, f"docs/look.md's tables are out of date: run `{COMMAND}`"


def test_the_tables_hold_every_kind_of_value():
    tables = build.tables_text(DATA)
    for found in ("#C56F61", "0.55", "−0.015em", "11.5 / 15", "10 / 2", "9 / 1", "32", "Segoe UI", "Consolas", "▲", "0.4"):
        assert found in tables, found


@pytest.mark.parametrize("row", TABLE_ROWS)
def test_the_tables_hold_rows_written_by_hand(row):
    assert (REPOSITORY / "docs" / "look.md").read_text(encoding="utf-8").splitlines().count(row) == 1


def test_a_changed_colour_without_the_command_is_caught():
    changed = copy.deepcopy(DATA)
    changed["themes"]["dark"]["colours"]["canopy"]["hex"] = "#17211F"
    assert build.css_text(changed) != (FOLDER / "look.css").read_text(encoding="utf-8")
    assert build.tables_text(changed) not in (REPOSITORY / "docs" / "look.md").read_text(encoding="utf-8")


def test_the_command_writes_the_same_bytes_twice(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # in no copy of LeafPeek, wherever pytest was started (leafpeek/own_tree.py)
    document = tmp_path / "look.md"
    document.write_text((REPOSITORY / "docs" / "look.md").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "library").mkdir()
    places = ["--css", str(tmp_path / "look.css"), "--mark", str(tmp_path / "mark.svg"), "--docs", str(document),
              "--library", str(tmp_path / "library" / "look")]
    build.main(places)
    written = lambda: {path.relative_to(tmp_path).as_posix(): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}  # noqa: E731
    first = written()
    build.main(places)
    assert written() == first
    assert first["look.css"] == (FOLDER / "look.css").read_bytes()
    assert first["mark.svg"] == (FOLDER / "mark.svg").read_bytes()
    assert first["look.md"] == (REPOSITORY / "docs" / "look.md").read_bytes()
    library = REPOSITORY / "web" / "library" / "look"
    for name in ("look.css", "mark.svg", "look.json"):  # the library's copies: as the repository holds them, and as leafpeek/look's
        assert first[f"library/look/{name}"] == (library / name).read_bytes() == (FOLDER / name).read_bytes()


def test_the_command_says_when_there_is_no_document(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # in no copy of LeafPeek, wherever pytest was started (leafpeek/own_tree.py)
    build.main(["--css", str(tmp_path / "look.css"), "--mark", str(tmp_path / "mark.svg"), "--docs", str(tmp_path / "none.md"),
                "--library", str(tmp_path / "none" / "look")])
    out = capsys.readouterr().out
    assert "skipped the tables" in out
    assert "skipped the library's copies" in out
    assert not (tmp_path / "none.md").exists()
    assert not (tmp_path / "none").exists()


@pytest.mark.parametrize("help_only", [False, True], ids=["with places", "with --help"])
@pytest.mark.parametrize("held", [(), ("pyproject.toml",), ("docs/look.md",)], ids=["neither", "only pyproject.toml", "only docs/look.md"])
def test_the_command_refuses_outside_a_source_tree(held, help_only, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)  # in no copy of LeafPeek, wherever pytest was started (leafpeek/own_tree.py)
    installed, out = tmp_path / "installed", tmp_path / "out"
    (installed / "docs").mkdir(parents=True)
    (out / "library").mkdir(parents=True)
    for name in held:
        (installed / name).write_text("", encoding="utf-8")
    monkeypatch.setattr(build, "TREE", installed)
    before = sorted(tmp_path.rglob("*"))
    with pytest.raises(SystemExit) as stopped:
        build.main(["--help"] if help_only else ["--css", str(out / "look.css"), "--mark", str(out / "mark.svg"), "--docs", str(out / "look.md"),
                                                 "--library", str(out / "library" / "look")])
    assert stopped.value.code == 2
    written, refused = capsys.readouterr()
    assert not written
    assert "runs only in a copy of the LeafPeek repository" in refused and str(installed) in refused
    assert sorted(tmp_path.rglob("*")) == before


def test_the_worktree_check_comes_before_the_source_tree_check(tmp_path, monkeypatch, capsys):
    """An installed copy started inside a copy of the repository: the first check's message gives the command that works there."""
    (tmp_path / "repository" / "leafpeek").mkdir(parents=True)
    (tmp_path / "repository" / "leafpeek" / "__init__.py").write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path / "repository")
    monkeypatch.setattr(build, "TREE", tmp_path / "installed")
    with pytest.raises(SystemExit) as stopped:
        build.main(["--no-such-option"])
    assert stopped.value.code == 1
    refused = capsys.readouterr().err
    assert "To run that copy's own code" in refused and "runs only in a copy" not in refused


def test_each_generated_file_says_it_is_generated():
    for name in ("look.css", "mark.svg"):
        head = (FOLDER / name).read_text(encoding="utf-8").splitlines()[0]
        assert "generated" in head and "look.json" in head and COMMAND in head, name


# Spec test 7: the CSS, checked against declarations written by hand

@pytest.mark.parametrize("declaration", DECLARATIONS)
def test_the_css_declares(declaration):
    assert declaration in (FOLDER / "look.css").read_text(encoding="utf-8")


def test_every_mockup_name_is_defined():
    css = (FOLDER / "look.css").read_text(encoding="utf-8")
    for name in ("canopy", "understory", "bark", "vellum", "lichen", "moss", "lantern", "good", "bad", "warning", "unknown",
                 "remembered", "info", "glass", "leaf", "leaf-btn", "leaf-chip", *(f"s{n}" for n in range(1, 9)), "face", "mono"):
        assert re.search(rf"^  --{name}: ", css, re.MULTILINE), name


def test_the_css_is_one_root_block():
    css = (FOLDER / "look.css").read_text(encoding="utf-8")
    assert css.count("{") == 1 and ":root {" in css and css.rstrip().endswith("}")


# Spec test 8: the mark

def test_the_mark_has_each_colour_in_its_place():
    """The colours are the icon's (docs/brand/leafpeek-icon.svg), written by hand, so that two of them changing places fails: a
    dark leaf with a green outline, and a light eye with a dark middle and a blue light in it."""
    svg = "{http://www.w3.org/2000/svg}"
    root = ElementTree.fromstring((FOLDER / "mark.svg").read_text(encoding="utf-8"))
    assert root.tag == f"{svg}svg"
    shapes = [(shape.tag.removeprefix(svg), shape.get("r"), shape.get("fill"), shape.get("stroke"))
              for shape in root.iter() if shape.tag not in (f"{svg}svg", f"{svg}title")]
    assert shapes == [("path", None, "#17211E", "#7FD68A"),  # the leaf: canopy, with good's green round it
                      ("circle", "7.5", "#ECE7D8", None),  # the eye: vellum
                      ("circle", "4.75", "#17211E", None),  # its middle: canopy
                      ("circle", "2", "#9FB7FF", None)]  # the light in it: lantern


# Spec tests 2 and 3: complete, and the approved values

def test_the_colours_are_the_approved_ones():
    for name, hex_colour in COLOURS.items():
        assert look.colour(name).hex == hex_colour
    assert set(DATA["themes"]["dark"]["colours"]) == set(COLOURS)


def test_a_colour_has_its_channels():
    lantern = look.colour("lantern")
    assert (lantern.red, lantern.green, lantern.blue, lantern.opacity) == (159, 183, 255, 1.0)


def test_the_tones_are_the_approved_ones():
    assert set(DATA["themes"]["dark"]["tones"]) == set(TONES)
    for name, (hex_colour, mark, price_mark) in TONES.items():
        found = look.tone(name)
        assert (found.colour.hex, found.mark, found.price_mark) == (hex_colour, mark, price_mark), name
        assert found.text.hex == COLOURS["canopy"], name
    assert look.tone("neutral").fill.hex == COLOURS["lichen"]
    assert look.tone("remembered").shows_age and not look.tone("good").shows_age


def test_the_strengths_are_the_approved_ones():
    for (name, strength), (fill, text) in STRENGTHS.items():
        found = look.tone(name, strength)
        assert (found.fill.hex, found.text.hex) == (fill, text), (name, strength)


def test_only_good_and_bad_have_strengths():
    with pytest.raises(ValueError):
        look.tone("warning", 2)
    with pytest.raises(ValueError):
        look.tone("good", 4)


def test_the_colours_with_opacity():
    for name, (channels, opacity) in WITH_OPACITY.items():
        found = look.colour(name)
        assert ((found.red, found.green, found.blue), found.opacity) == (channels, opacity), name
    assert look.DIMMED == 0.4


def test_the_steps():
    for name, (size, line, weight) in STEPS.items():
        found = look.step(name)
        assert (found.size, found.line, found.weight) == (size, line, weight), name
    assert look.step("mono").face == "mono" and look.step("body").face == "system"
    with pytest.raises(KeyError, match="web only"):
        look.step("display")


def test_the_faces():
    assert look.face("system").windows == "Segoe UI" and look.face("mono").windows == "Consolas"
    assert look.face("system").web == 'system-ui, -apple-system, "Segoe UI", sans-serif'


def test_the_corners_spacing_and_sizes():
    for name, (large, small) in CORNERS.items():
        assert (look.corners(name).large, look.corners(name).small) == (large, small), name
    assert look.SPACING == (2, 4, 6, 8, 12, 16, 24, 32)
    assert (look.BORDER, look.HIT_TARGET, look.OUTLINES, look.FOCUS_WIDTH, look.FOCUS_OFFSET) == (1, 20, (1, 2), 2, 2)


def test_an_unknown_name_is_refused():
    for reader in (look.colour, look.tone, look.step, look.corners, look.face):
        with pytest.raises(KeyError):
            reader("no such name")


def test_every_hex_is_six_digits():
    for hex_colour in re.findall(r'"(#[^"]*)"', (FOLDER / "look.json").read_text(encoding="utf-8")):
        assert re.fullmatch(r"#[0-9A-F]{6}", hex_colour), hex_colour


def _broken(tmp_path, change) -> Path:
    data = copy.deepcopy(DATA)
    change(data)
    path = tmp_path / "look.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_a_missing_tone_is_refused(tmp_path):
    path = _broken(tmp_path, lambda data: data["themes"]["dark"]["tones"].pop("warning"))
    with pytest.raises(ValueError, match="warning"):
        look.load(path)


def test_a_reference_to_no_colour_is_refused(tmp_path):
    path = _broken(tmp_path, lambda data: data["themes"]["dark"]["with_opacity"]["glass"].update(colour="nothing"))
    with pytest.raises(ValueError, match="glass"):
        look.load(path)


def test_a_bad_hex_is_refused(tmp_path):
    path = _broken(tmp_path, lambda data: data["themes"]["dark"]["colours"]["bark"].update(hex="#34463"))
    with pytest.raises(ValueError, match="bark"):
        look.load(path)


def test_a_missing_step_is_refused(tmp_path):
    path = _broken(tmp_path, lambda data: data["steps"].pop("chip"))
    with pytest.raises(ValueError, match="chip"):
        look.load(path)


REMOVED = object()  # in BROKEN: the key is taken out
CHIP = {"fill": "good", "text": "canopy"}

# A broken look.json each: its name, what is set where (a dotted path from the top), and what the message must name.
BROKEN = [
    # Values of the wrong type, and keys that are missing
    ("tone-loop", {"themes.dark.tones.warning.colour": "unknown", "themes.dark.tones.unknown.colour": "warning"},
     ["themes.dark.tones.", "warning", "unknown"]),
    ("tone-of-itself", {"themes.dark.tones.good.colour": "good"}, ["themes.dark.tones.good.colour", "good → good"]),
    ("opacity-text", {"themes.dark.with_opacity.glass.opacity": "0.9"},
     ['themes.dark.with_opacity.glass.opacity is "0.9", not a number']),
    ("opacity-above-1", {"themes.dark.with_opacity.glass.opacity": 1.5}, ["themes.dark.with_opacity.glass.opacity"]),
    ("opacity-no-use", {"themes.dark.with_opacity.glass.use": REMOVED}, ["themes.dark.with_opacity.glass.use"]),
    ("border-no-value", {"sizes.border.value": REMOVED}, ["sizes.border.value"]),
    ("border-no-css", {"sizes.border.css": REMOVED}, ["sizes.border.css"]),
    ("border-below-0", {"sizes.border.value": -1}, ["sizes.border.value"]),
    ("dimmed-no-value", {"opacities.dimmed.value": REMOVED}, ["opacities.dimmed.value"]),
    ("dimmed-above-1", {"opacities.dimmed.value": 40}, ["opacities.dimmed.value"]),
    ("size-px", {"steps.body.web.size": "12px"}, ["steps.body.web.size"]),
    ("tracking-em", {"steps.body.web.tracking": "0.1em"}, ["steps.body.web.tracking"]),
    ("size-as-text", {"steps.body.web.size": "12"}, ["steps.body.web.size"]),
    ("size-nan", {"steps.body.web.size": float("nan")}, ["steps.body.web.size"]),
    ("size-past-any-float", {"steps.body.web.size": 10 ** 400}, ["steps.body.web.size"]),
    ("size-0", {"steps.body.overlay.size": 0}, ["steps.body.overlay.size"]),
    ("overlay-a-list", {"steps.body.overlay": []}, ["steps.body.overlay"]),
    ("weight-bold", {"steps.body.weight": "bold"}, ["steps.body.weight"]),
    ("weight-0", {"steps.body.weight": 0}, ["steps.body.weight"]),
    ("weight-true", {"steps.body.weight": True}, ["steps.body.weight"]),
    ("step-face-a-list", {"steps.body.face": ["system"]}, ["steps.body.face"]),
    ("corner-text", {"corners.chip.large": "5"}, ["corners.chip.large"]),
    ("strength-3", {"themes.dark.strengths.good.3": CHIP}, ["themes.dark.strengths.good.3"]),
    ("strength-x", {"themes.dark.strengths.good.x": CHIP}, ["themes.dark.strengths.good.x"]),
    ("strength-of-warning", {"themes.dark.strengths.warning": {"1": CHIP, "2": CHIP}}, ["themes.dark.strengths.warning"]),
    ("colour-no-use", {"themes.dark.colours.bark.use": REMOVED}, ["themes.dark.colours.bark.use"]),
    ("colour-use-bar", {"themes.dark.colours.bark.use": "borders | dividers"}, ["themes.dark.colours.bark.use"]),
    ("colour-use-two-lines", {"themes.dark.colours.bark.use": "borders\ndividers"}, ["themes.dark.colours.bark.use"]),
    ("step-no-use", {"steps.body.use": REMOVED}, ["steps.body.use"]),
    ("mark-number", {"themes.dark.tones.good.mark": 1}, ["themes.dark.tones.good.mark"]),
    ("shows-age-text", {"themes.dark.tones.remembered.shows_age": "no"}, ["themes.dark.tones.remembered.shows_age"]),
    ("with-opacity-a-list", {"themes.dark.with_opacity": []}, ["themes.dark.with_opacity"]),
    ("spacing-true", {"spacing.2": True}, ["spacing.2"]),
    ("spacing-0", {"spacing.2": 0}, ["spacing.2"]),
    ("face-web-number", {"faces.mono.web": 1}, ["faces.mono.web"]),
    # CSS names that are given twice, or are not names
    ("opacity-named-canopy", {"themes.dark.with_opacity.canopy": {"colour": "vellum", "opacity": 0.5, "use": "x"}},
     ["--canopy", "themes.dark.colours.canopy", "themes.dark.with_opacity.canopy"]),
    ("corner-css-canopy", {"corners.chip.css": "canopy"}, ["--canopy", "themes.dark.colours.canopy", "corners.chip.css"]),
    ("corner-css-space", {"corners.chip.css": "leaf chip"}, ["corners.chip.css"]),
    ("size-css-empty", {"sizes.border.css": ""}, ["sizes.border.css"]),
    ("colour-good-chip", {"themes.dark.colours.good-chip": {"hex": "#7FD68A", "use": "x"}},
     ["--good-chip", "themes.dark.colours.good-chip", "themes.dark.tones.good"]),
]


def _set(data, where: str, value) -> None:
    *above, last = [int(key) if key.isdigit() and where.startswith("spacing.") else key for key in where.split(".")]
    for key in above:
        data = data[key]
    if value is REMOVED:
        del data[last]
    else:
        data[last] = value


@pytest.mark.parametrize("changes, named", [case[1:] for case in BROKEN], ids=[case[0] for case in BROKEN])
def test_a_broken_file_is_refused_by_key(changes, named, tmp_path):
    """Refused by `check`, through `load`, and only with ValueError: anything else is an error that names no key."""
    path = _broken(tmp_path, lambda data: [_set(data, where, value) for where, value in changes.items()])
    with pytest.raises(ValueError) as refused:
        look.load(path)
    message = str(refused.value)
    assert message.startswith("look.json: ")
    for text in named:
        assert text in message, message


def test_a_key_the_look_does_not_know_is_allowed(tmp_path):
    path = _broken(tmp_path, lambda data: [_set(data, where, 1) for where in ("later", "steps.body.later", "themes.dark.tones.good.later")])
    assert look.load(path)["later"] == 1


def _canopy_twice() -> str:
    """look.json's text with a second canopy after the first."""
    whole = (FOLDER / "look.json").read_text(encoding="utf-8")
    first = '"canopy": {"hex": "#17211E", "use": "the surface"},'
    assert whole.count(first) == 1
    return whole.replace(first, first + ' "canopy": {"hex": "#FFFFFF", "use": "the surface"},')


def test_a_key_written_twice_is_refused_by_load(tmp_path):
    path = tmp_path / "look.json"
    path.write_text(_canopy_twice(), encoding="utf-8")
    with pytest.raises(ValueError, match=r"^look\.json: themes\.dark\.colours\.canopy is written twice$"):
        look.load(path)


def test_a_key_written_twice_is_refused_by_the_command(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # in no copy of LeafPeek, wherever pytest was started (leafpeek/own_tree.py)
    source, out = tmp_path / "source", tmp_path / "out"
    source.mkdir()
    out.mkdir()
    (source / "look.json").write_text(_canopy_twice(), encoding="utf-8")
    monkeypatch.setattr(build, "FOLDER", source)
    with pytest.raises(ValueError, match=r"^look\.json: themes\.dark\.colours\.canopy is written twice$"):
        build.main(["--css", str(out / "look.css"), "--mark", str(out / "mark.svg"), "--docs", str(out / "look.md"),
                    "--library", str(out / "library" / "look")])
    assert not list(out.iterdir())


@pytest.mark.parametrize("content, path", [
    ('{"a": 1, "a": 1}', "a"),
    ('{"a": [0, {"b": 1, "b": 2}]}', "a.1.b"),
    ('{"a": {"b": 1, "b": 2}, "a": {}}', "a"),  # the object with the inner one is itself dropped
], ids=["at the top", "in a list", "in a value that is replaced"])
def test_a_key_written_twice_is_named_by_its_path(content, path):
    with pytest.raises(ValueError, match=rf"^look\.json: {re.escape(path)} is written twice$"):
        look.parse(content)


def test_the_css_names_are_those_look_css_declares():
    declared = re.findall(r"^  --([^:]+): ", (FOLDER / "look.css").read_text(encoding="utf-8"), re.MULTILINE)
    found = [name for _, declarations in look.css_declarations(DATA) for name, _, _ in declarations]
    assert found == declared
    assert len(set(found)) == len(found) > 100


# Spec test 4: contrast on canopy

def test_text_colours_are_readable_on_canopy():
    canopy = COLOURS["canopy"]
    for name in ("vellum", "lichen", "lantern"):
        assert contrast(look.colour(name).hex, canopy) >= 4.5, name
    assert contrast(look.colour("moss").hex, canopy) >= 3.0
    for name in TONES:
        assert contrast(look.tone(name).colour.hex, canopy) >= 6.0, name


def test_every_chip_is_readable():
    for name in TONES:
        strengths = (1, 2, 3) if name in ("good", "bad") else (3,)
        for strength in strengths:
            found = look.tone(name, strength)
            assert contrast(found.fill.hex, found.text.hex) >= 4.5, (name, strength)


# Spec test 5: weights

@pytest.mark.parametrize("weight, name", [(400, "regular"), (500, "medium"), (600, "semibold"), (650, "semibold"), (700, "bold"),
                                          (900, "bold")])
def test_weights_have_names(weight, name):
    assert look.weight_name(weight) == name


# Spec test 6: no hand-written colour in the covered Python files

def test_no_hand_written_colour_in_the_look_code():
    for path in FOLDER.glob("*.py"):
        assert not re.findall(r"#[0-9A-Fa-f]{6}\b", path.read_text(encoding="utf-8")), path.name


# The new overlay layout's criterion 12 (the parent's criterion 2): the host, the overlay and the canvases take their colours from
# the look. Only these (file, value) pairs stay, each for its reason; a pair listed here that is no longer found fails too, so the
# list never outlives its reasons. Paths are from leafpeek/.
COVERED = ("host/*.py", "overlay.py", "platform/mac/overlay.py", "platform/win/*.py")
ANY = "any"  # every value in the file
ALLOWED = {
    ("overlay.py", "#00ff00"): "the default colour of Box and Line in the plugin protocol, and the example in the colour error message",
    ("overlay.py", "#ffffff"): "the default colour of Text in the plugin protocol",
    ("overlay.py", "#000000"): "the placeholder Button and Dialog pass to _check, which then checks only their numbers; never drawn",
    **{("host/ui_parts.py", value): "a value of the protocol's colour map: plugins send it, and it is mapped to the look, never drawn"
       for value in ("#ff5050", "#ffe060", "#ffffff", "#00ff00", "#40ff80", "#60d060", "#60c0ff", "#e080ff", "#c0c0c0")},
    ("host/settings_window.py", ANY): "until part 5 replaces the window",
}


def test_the_host_the_overlay_and_the_canvases_take_their_colours_from_the_look():
    root = REPOSITORY / "leafpeek"
    found = {(path.relative_to(root).as_posix(), value.lower())
             for pattern in COVERED for path in root.glob(pattern)
             for value in re.findall(r"#[0-9A-Fa-f]{6}\b", path.read_text(encoding="utf-8"))}
    anywhere = {name for name, value in ALLOWED if value == ANY}
    assert {pair for pair in found if pair not in ALLOWED and pair[0] not in anywhere} == set()
    assert {pair for pair in ALLOWED if pair[1] != ANY and pair not in found} == set()  # a listed pair that is gone
    assert all(any(name == pair[0] for pair in found) for name in anywhere)


# Spec test 9: the packaged files

def test_the_look_files_are_packaged():
    found = tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["leafpeek"]
    for name in ("look/look.json", "look/look.css", "look/mark.svg"):
        assert name in found
        assert look.text(name.split("/")[1]) == (FOLDER / name.split("/")[1]).read_text(encoding="utf-8")


def test_text_reads_only_the_look_files():
    with pytest.raises(KeyError):
        look.text("__init__.py")


# Who reads the look so far: the UI parts (tones' colours on today's overlay and in panel.html, and /look.css; the UI parts item),
# the canvases, for font names and weights (overlay canvases item), the sample sheet, the browser check's and the share's
# pages, through /look.css, and the Market Analyzer, for the colours of the player's own last price on the game. A later part that starts drawing with it adds its files here. Paths are from leafpeek/.
READERS = {"host/process.py", "host/overlay_layout.py", "host/ui_parts.py", "overlay.py", "host/web_page.py", "ui_parts.py",
           "platform/win/drawing.py", "platform/mac/overlay.py", "devtools/canvas_sample.py",
           "plugins/market_analyzer/main.py",
           "tools/browser_check.py", "tools/browser_share.py"}


def test_only_the_ui_parts_and_the_canvases_read_the_look_yet():
    """Nothing read the look in its own part (spec, Non-goals); the UI parts were the first to draw with it, the canvases read
    fonts and weights from it, and the new overlay layout draws with it through its layout module (the screen reads it only
    through that)."""
    import ast

    def reads(path) -> bool:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import) and any(a.name.startswith("leafpeek.look") for a in node.names):
                return True
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("leafpeek.look"):
                return True
            if isinstance(node, ast.ImportFrom) and node.module == "leafpeek" and any(a.name == "look" for a in node.names):
                return True
        return False

    root = REPOSITORY / "leafpeek"
    users = {path.relative_to(root).as_posix() for path in root.rglob("*.py") if "look" not in path.relative_to(root).parts[:1] and reads(path)}
    assert users == READERS
