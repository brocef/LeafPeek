"""The npm workspace and the web library, checked with no Node (docs/design.md, "The web library and the workspace").

The library's own tests are Vitest, run by `npm test` at the repository's root; these are the parts a Python test can check
from the files alone, so a contributor who never installs Node still cannot break them."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.host.plugins import ONLY_IN_RUST

REPOSITORY = Path(__file__).resolve().parents[1]
WEB = REPOSITORY / "web"
LIBRARY = WEB / "library"
PANELS = LIBRARY / "src" / "read" / "panels.json"
WORKSPACES = ["web/library", "web/local-app", "web/next-check"]
LOCK_FILES = {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml"}
IGNORED = ["node_modules/x", "web/library/node_modules/x", "web/library/dist/x", "web/next-check/.next/x", "web/next-check/next-env.d.ts"]
EXPORTS = {".", "./reader", "./overlay", "./share", "./styles.css", "./look.css", "./look.json", "./mark.svg"}
# The panels in the order the Overview lists them (the parent spec's "What is read").
PANEL_ORDER = ["status_bar", "minimap", "change_channel", "gain_messages", "inventory", "shop", "player_shop", "descriptions"]
HEX_COLOUR = re.compile(r"#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b")
LEFT_OUT = {"node_modules", "dist"}  # folders the hex check does not read, wherever they are


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _git(*arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *arguments], cwd=REPOSITORY, capture_output=True, check=False)


def test_the_workspace_is_private_names_its_folders_and_pins_node():
    root = _json(REPOSITORY / "package.json")
    assert root["private"] is True
    assert root["workspaces"] == WORKSPACES
    assert root["engines"] == {"node": "24.x"}
    assert (REPOSITORY / "package-lock.json").is_file()
    listed = _git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    assert listed.returncode == 0
    names = [name for name in listed.stdout.decode("utf-8").split("\0") if name]
    # The library's folders only: a program that stands outside the workspace has a lock file of its own.
    other_locks = [name for name in names if Path(name).name in LOCK_FILES and name != "package-lock.json" and
                   ("/" not in name or name.startswith("web/"))]
    assert other_locks == []
    for path in IGNORED:
        assert _git("check-ignore", "-q", "--no-index", path).returncode == 0, f"{path} is not ignored by Git"


def test_the_library_keeps_react_as_a_peer():
    package = _json(LIBRARY / "package.json")
    assert package["name"] == "@leafpeek/web"
    assert package["private"] is True
    for name in ("react", "react-dom"):
        assert name in package["peerDependencies"]
        assert name not in package.get("dependencies", {})
    assert set(package["exports"]) == EXPORTS


def test_the_library_s_look_copies_are_current():
    """The copies `python -m leafpeek.look.build` writes for the library are leafpeek/look's files, byte for byte."""
    for name in ("look.css", "look.json", "mark.svg"):
        assert (LIBRARY / "look" / name).read_bytes() == (REPOSITORY / "leafpeek" / "look" / name).read_bytes(), name


def _web_files() -> list[Path]:
    found = []
    for folder in (LIBRARY, WEB / "local-app"):
        if not folder.is_dir():
            continue
        for path in folder.rglob("*"):
            relative = path.relative_to(folder)
            if not path.is_file() or LEFT_OUT & set(relative.parts) or (folder == LIBRARY and relative.parts[0] == "look"):
                continue
            found.append(path)
    return found


def test_no_colour_written_in_hex_under_web():
    """Colours come only from look.css's variables, or from the view; the library's own copies of the look are left out."""
    files = _web_files()
    assert files, "read no file under web/library"
    written = [f"{path.relative_to(REPOSITORY)}: {match}" for path in files
               for match in HEX_COLOUR.findall(path.read_text(encoding="utf-8", errors="replace"))]
    assert written == []


def problems(panels: list[dict], readers: list[tuple[str, str]]) -> list[str]:
    """What is wrong with panels.json for these readers, each (panel, name): a reader missing or under another panel, a key or
    panel no reader has, or the panels out of the Overview's order."""
    found = []
    listed = {key: entry["panel"] for entry in panels for key in entry["keys"]}
    for panel, name in readers:
        if name not in listed:
            found.append(f"the reader {name} ({panel}) is missing")
        elif listed[name] != panel:
            found.append(f"the reader {name} is listed under {listed[name]}, not its panel {panel}")
    names = {name for _, name in readers}
    found += [f"the key {key} is no built-in reader's" for key in listed if key not in names]
    found += [f"the panel {entry['panel']} is no built-in reader's" for entry in panels if entry["panel"] not in {p for p, _ in readers}]
    if [entry["panel"] for entry in panels] != PANEL_ORDER:
        found.append("the panels are not in the Overview's order")
    return found


def test_panels_json_names_every_built_in_reader_under_its_panel():
    """But for the two panels that only the Rust version reads; rust/dev/tests/repository/web.rs looks at all of them."""
    panels = [entry for entry in _json(PANELS) if entry["panel"] not in ONLY_IN_RUST]
    assert len(panels) == len(_json(PANELS)) - len(ONLY_IN_RUST)
    readers = [(reader.panel, reader.name) for extension in BUILT_IN_EXTENSIONS for reader in extension.readers]
    assert all(set(entry) == {"panel", "shown_as", "keys"} for entry in panels)
    assert problems(panels, readers) == []
    # A reader added to a built-in extension, without the file changing, is caught.
    assert problems(panels, [*readers, ("status_bar", "made_up_text")]) == ["the reader made_up_text (status_bar) is missing"]
