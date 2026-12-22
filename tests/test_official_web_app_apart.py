"""The official LeafPeek web app is no part of the library (docs/design.md, section 1).

The app uses the library, and the library neither uses nor names the app: someone who works on the library, or builds on it,
meets none of the app's code. This file is the one place in the library's code that writes its name."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
APP = "official-web-app"
LIBRARY = ["leafpeek", "web", "examples", "guides", "tools", "tests"]
NAMED = "official[-_ ](leafpeek )?web[-_ ]app"  # its folder, its npm package or its name in words, in any case


def _naming(root: Path) -> list[str]:
    """The library's files that name the app, also those not yet added to Git, this file left out."""
    found = subprocess.run(["git", "-C", str(root), "grep", "--untracked", "-lIiE", NAMED, "--", *LIBRARY,
                            f":!tests/{Path(__file__).name}"], capture_output=True, check=False)
    assert found.returncode in (0, 1), found.stderr.decode("utf-8")  # 1: nothing found
    return found.stdout.decode("utf-8").splitlines()


def _held(package: dict, lock: dict) -> list[str]:
    """What in the root's npm files would install or run the app: a workspace that is not the library's, or the app in the lock file."""
    return [folder for folder in package["workspaces"] if not folder.startswith("web/")] + [
        path for path, entry in lock["packages"].items()
        if path and APP in f"{path} {entry.get('name')} {entry.get('resolved')}"]


def test_nothing_in_the_library_names_the_app():
    assert (REPOSITORY / APP / "package.json").is_file(), "the app has moved: this test would find nothing"
    assert _naming(REPOSITORY) == []


@pytest.mark.parametrize("line", ['import { log } from "../../official-web-app/shared/log.ts";', 'from "@leafpeek/official-web-app"',
                                  "# as the official LeafPeek web app does"])
def test_a_file_that_names_the_app_is_found(tmp_path, line):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    for folder in LIBRARY:
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "a.txt").write_text("the local web app\n", encoding="utf-8")
    assert _naming(tmp_path) == []
    (tmp_path / "web" / "b.ts").write_text(line + "\n", encoding="utf-8")
    assert _naming(tmp_path) == ["web/b.ts"]


def test_the_roots_npm_files_hold_nothing_of_the_app():
    package, lock = (json.loads((REPOSITORY / name).read_text(encoding="utf-8")) for name in ("package.json", "package-lock.json"))
    assert _held(package, lock) == []
    assert APP not in json.dumps(package), "a command of the root names the app"
    # As npm writes it when the app is made a workspace.
    lock["packages"] |= {APP: {"name": f"@leafpeek/{APP}"}, f"node_modules/@leafpeek/{APP}": {"resolved": APP, "link": True}}
    assert _held({"workspaces": [*package["workspaces"], APP]}, lock) == [APP, APP, f"node_modules/@leafpeek/{APP}"]
