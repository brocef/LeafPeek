"""Writes what is made from look.json: look.css (the web pages' CSS variables), mark.svg (LeafPeek's plain mark), the value
tables in docs/look.md, and the web library's copies of look.css, look.json and mark.svg in web/library/look/. Run
`python -m leafpeek.look.build` after changing look.json; never edit what it writes by hand.

`tests/test_look.py` and `tests/test_web_library.py` fail when any of them differs from what this would write now.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from leafpeek import own_tree
from leafpeek.look import THEME, check, resolve

FOLDER = Path(__file__).resolve().parent
DOCUMENT = FOLDER.parents[1] / "docs" / "look.md"  # only in the source tree; an installed copy has none
LIBRARY = FOLDER.parents[1] / "web" / "library" / "look"  # the web library's copies; only the source tree has web/library
COMMAND = "python -m leafpeek.look.build"
NOTICE = f"generated from leafpeek/look/look.json by {COMMAND}; do not edit"
BEGIN = f"<!-- The tables below are {NOTICE}. -->"
END = "<!-- End of the generated tables. -->"

# The plain mark: the icon's leaf-corner outline and its eye (docs/brand/leafpeek-icon.svg), drawn by hand on a 32-unit grid.
# Colours are look names, filled in from the file, so the mark changes with the look.
MARK = """<!-- {notice} -->
<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">
  <title>LeafPeek</title>
  <path d="M15.5 2H27.5C28.9 2 30 3.1 30 4.5V15.5C30 23.5 23.5 30 15.5 30H4.5C3.1 30 2 28.9 2 27.5V16.5C2 8.5 8.5 2 15.5 2Z" fill="{canopy}" stroke="{good}" stroke-width="2"/>
  <circle cx="16" cy="16" r="7.5" fill="{vellum}"/>
  <circle cx="16" cy="16" r="4.75" fill="{canopy}"/>
  <circle cx="17.5" cy="17" r="2" fill="{lantern}"/>
</svg>
"""


def number(value: float) -> str:
    """1 as "1", 1.45 as "1.45": a whole number without its ".0"."""
    return str(int(value)) if float(value).is_integer() else repr(float(value))


def _hex(theme: dict, value: str, where: str) -> str:
    return resolve(theme, value, where)


def _rgba(hex_text: str, opacity: float) -> str:
    return f"rgba({int(hex_text[1:3], 16)}, {int(hex_text[3:5], 16)}, {int(hex_text[5:7], 16)}, {number(opacity)})"


def _tracking(value: float) -> str:
    return "0" if value == 0 else f"{number(value)}em"


def _strengths(theme: dict, name: str) -> list[tuple[int, str, str]]:
    """(strength, fill, text) for a tone with strengths, 1 to 3."""
    tone = theme["tones"][name]
    found = [(int(level), _hex(theme, chip["fill"], name), _hex(theme, chip["text"], name))
             for level, chip in sorted(theme["strengths"][name].items())]
    return found + [(3, _hex(theme, tone.get("chip_fill", tone["colour"]), name), _hex(theme, tone["chip_text"], name))]


def css_text(data: dict) -> str:
    """The CSS variables, one `:root` block in a fixed order (spec Decision 5)."""
    check(data)
    theme = data["themes"][THEME]
    lines = [f"/* {NOTICE}. */", ":root {", "  /* colours */"]
    lines += [f"  --{name}: {colour['hex']};" for name, colour in theme["colours"].items()]
    lines.append("  /* tones: the colour, a chip's fill and the chip's text */")
    for name, tone in theme["tones"].items():
        lines += [f"  --{name}: {_hex(theme, tone['colour'], name)};",
                  f"  --{name}-chip: {_hex(theme, tone.get('chip_fill', tone['colour']), name)};",
                  f"  --{name}-chip-text: {_hex(theme, tone['chip_text'], name)};"]
    lines.append("  /* strengths: deal scales, 3 is the tone's own colour */")
    for name in theme["strengths"]:
        for level, fill, text in _strengths(theme, name):
            lines += [f"  --{name}-{level}: {fill};", f"  --{name}-{level}-text: {text};"]
    lines.append("  /* colours with opacity, and opacities */")
    lines += [f"  --{name}: {_rgba(_hex(theme, entry['colour'], name), entry['opacity'])};" for name, entry in theme["with_opacity"].items()]
    lines += [f"  --{name}: {number(entry['value'])};" for name, entry in data["opacities"].items()]
    lines.append("  /* corners: top-left, top-right, bottom-right, bottom-left */")
    lines += [f"  --{c['css']}: {number(c['large'])}px {number(c['small'])}px {number(c['large'])}px {number(c['small'])}px;"
              for c in data["corners"].values()]
    lines.append("  /* spacing */")
    lines += [f"  --s{n}: {number(value)}px;" for n, value in enumerate(data["spacing"], 1)]
    lines.append("  /* sizes */")
    lines += [f"  --{s['css']}: {number(s['value'])}px;" for s in data["sizes"].values() if s["css"]]
    lines.append("  /* type */")
    lines += [f"  --face: {data['faces']['system']['web']};", f"  --mono: {data['faces']['mono']['web']};"]
    for name, step in data["steps"].items():
        web = step["web"]
        lines += [f"  --type-{name}-size: {number(web['size'])}px;", f"  --type-{name}-weight: {step['weight']};",
                  f"  --type-{name}-line: {number(web['line'])};", f"  --type-{name}-tracking: {_tracking(web['tracking'])};"]
    lines.append("}")
    return "\n".join(lines) + "\n"


def mark_text(data: dict) -> str:
    """The plain mark, in the look's colours (spec Decision 4)."""
    check(data)
    theme = data["themes"][THEME]
    return MARK.format(notice=NOTICE + ". It is LeafPeek's plain mark, from docs/brand/leafpeek-icon.svg",
                       **{name: _hex(theme, name, "the mark") for name in ("canopy", "good", "vellum", "lantern")})


def _code(theme: dict, value: str) -> str:
    hex_text = _hex(theme, value, value)
    return f"`{hex_text}`" if value == hex_text else f"{value} (`{hex_text}`)"


def _table(head: Sequence[str], rows: list[Sequence[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(row) + " |" for row in rows), ""]


def tables_text(data: dict) -> str:
    """Every value in the file as Markdown tables, for docs/look.md."""
    check(data)
    theme = data["themes"][THEME]
    out = ["### Colours", ""]
    out += _table(("Name", "Hex", "Use"), [(name, f"`{c['hex']}`", c["use"]) for name, c in theme["colours"].items()])
    out += ["### Tones", ""]
    out += _table(("Tone", "Colour", "Mark", "Chip fill", "Chip text", "Means"),
                  [(f"`{name}`", _code(theme, t["colour"]),
                    "an age" if t.get("shows_age") else " or ".join(filter(None, (t.get("mark"), t.get("price_mark") and f"{t['price_mark']} for a price"))) or "none",
                    _code(theme, t.get("chip_fill", t["colour"])), _code(theme, t["chip_text"]), t["means"])
                   for name, t in theme["tones"].items()])
    out += ["### Strengths", "", "For `good` and `bad` on a scale, such as a deal. Each is a chip's fill and its text; 3 is the "
            "tone's own colour.", ""]
    out += _table(("Tone", "1", "2", "3"), [(f"`{name}`", *(f"`{fill}`, {_code(theme, text)} text" for _, fill, text in _strengths(theme, name)))
                                            for name in theme["strengths"]])
    out += ["### Colours with opacity", ""]
    out += _table(("Name", "Is", "Use"), [(name, f"{e['colour']} at {number(e['opacity'])}", e["use"]) for name, e in theme["with_opacity"].items()])
    out += _table(("Opacity", "Value", "Use"), [(name, number(e["value"]), e["use"]) for name, e in data["opacities"].items()])
    out += ["### Type", ""]
    out += _table(("Face", "Web", "Mac", "Windows"), [(name, f"`{f['web']}`", f["mac"], f["windows"]) for name, f in data["faces"].items()])
    rows = []
    for name, s in data["steps"].items():
        overlay = f"{number(s['overlay']['size'])} / {number(s['overlay']['line'])}" if s["overlay"] else "none (web only)"
        tracking = _tracking(s["web"]["tracking"]).replace("-", "−")
        rows.append((name, overlay, f"{number(s['web']['size'])} / {number(s['web']['line'])}", str(s["weight"]), tracking, s["face"], s["use"]))
    out += _table(("Step", "Overlay size / line", "Web size / line", "Weight", "Tracking (web)", "Face", "Use"), rows)
    out += ["### Spacing, corners and sizes", "", "Spacing steps: " + ", ".join(number(n) for n in data["spacing"]) + ".", ""]
    out += _table(("Corners", "Large / small", "CSS", "Use"),
                  [(name, f"{number(c['large'])} / {number(c['small'])}", f"`--{c['css']}`", c["use"]) for name, c in data["corners"].items()])
    out += _table(("Size", "Value", "CSS", "Use"),
                  [(name, number(s["value"]), f"`--{s['css']}`" if s["css"] else "none", s["use"]) for name, s in data["sizes"].items()])
    return "\n".join(out).rstrip("\n") + "\n"


def with_tables(document: str, tables: str) -> str:
    """The document with the text between its two marker lines replaced by `tables`."""
    if document.count(BEGIN) != 1 or document.count(END) != 1 or document.index(BEGIN) > document.index(END):
        raise ValueError(f"docs/look.md needs one line {BEGIN!r} and, after it, one line {END!r}")
    head, rest = document.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    return f"{head}{BEGIN}\n\n{tables}\n{END}{tail}"


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {path}")


def main(argv: Sequence[str] | None = None) -> None:
    words = sys.argv[1:] if argv is None else argv
    if refusal := own_tree.refusal(["-m", "leafpeek.look.build", *words]):  # first, before the options are read
        print(f"look.build: {refusal}", file=sys.stderr)
        raise SystemExit(1)
    parser = argparse.ArgumentParser(prog=COMMAND, description="Writes look.css, mark.svg, docs/look.md's tables and the web library's "
                                                               "copies of look.css, look.json and mark.svg from look.json.")
    parser.add_argument("--css", type=Path, default=FOLDER / "look.css")
    parser.add_argument("--mark", type=Path, default=FOLDER / "mark.svg")
    parser.add_argument("--docs", type=Path, default=DOCUMENT)
    parser.add_argument("--library", type=Path, default=LIBRARY, help="the folder of the web library's copies (web/library/look)")
    places = parser.parse_args(argv)
    data = check(json.loads((FOLDER / "look.json").read_text(encoding="utf-8")))
    css, mark = css_text(data), mark_text(data)
    _write(places.css, css)
    _write(places.mark, mark)
    if places.docs.is_file():
        _write(places.docs, with_tables(places.docs.read_text(encoding="utf-8"), tables_text(data)))
    else:
        print(f"skipped the tables: there is no {places.docs} (only the source tree has docs/look.md)")
    if places.library.parent.is_dir():
        places.library.mkdir(exist_ok=True)
        _write(places.library / "look.css", css)
        _write(places.library / "mark.svg", mark)
        (places.library / "look.json").write_bytes((FOLDER / "look.json").read_bytes())  # a copy, byte for byte
        print(f"wrote {places.library / 'look.json'}")
    else:
        print(f"skipped the library's copies: there is no {places.library.parent} (only the source tree has web/library)")


if __name__ == "__main__":
    main()
