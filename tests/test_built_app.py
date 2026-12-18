"""The built local web app matches its sources, checked with no Node (the parent spec's "Building, and keeping the build
current"; the local web app's spec, criteria 8, 9 and 11).

The app is built in the repository by `npm run build:app`, which writes leafpeek/host/web/app/ and, last, its
built-from.json: the hash of each input and each output. This test lists the inputs the same way the build does (the files
Git tracks under web/local-app/built-from-rules.json's folders and files, less what it leaves out) and fails, naming the
command to rebuild, on any difference. The failing cases run in copies made in tmp_path."""

from __future__ import annotations

import filecmp
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path, PurePosixPath

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
RULES = "web/local-app/built-from-rules.json"
APP = "leafpeek/host/web/app"
RECORD = "built-from.json"
REBUILD = "npm run build:app"
MOST_BYTES = 600 * 1024  # the committed build's limit (the parent plan, "Measured"); raising it is the orchestrator's decision
IGNORED = {".DS_Store", "Thumbs.db"}  # what Finder and Windows Explorer leave in a folder they show: never part of the build


def _rules(root: Path) -> dict:
    return json.loads((root / RULES).read_text(encoding="utf-8"))


def _hash(path: Path, rules: dict) -> str:
    """A file's SHA-256, a text file's with \\r\\n made \\n, as scripts/inputs.mjs takes it."""
    data = path.read_bytes()
    if path.suffix.lower() in rules["text_extensions"]:
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _left_out(path: str, rules: dict) -> bool:
    parts = path.split("/")
    return (any(path == folder or path.startswith(f"{folder}/") for folder in rules["left_out_folders"])
            or any(part in rules["left_out_folder_names"] for part in parts[:-1])
            or parts[-1] in rules["left_out_file_names"])


def inputs(root: Path, rules: dict) -> list[str]:
    """The files Git tracks under the rules' folders and files, less what they leave out, sorted. Raises ValueError, naming the
    file, for one whose extension is in neither of the rules' lists."""
    listed = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--", *rules["input_folders"], *rules["input_files"]],
                            capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    found = sorted({path for path in listed if path and not _left_out(path, rules) and (root / path).is_file()})
    for path in found:
        kind = PurePosixPath(path).suffix.lower()
        if kind not in rules["text_extensions"] and kind not in rules["binary_extensions"]:
            raise ValueError(f"{path} is an input of a kind the build does not know ({kind or 'no extension'}): add its extension to {RULES}")
    return found


def built(root: Path) -> list[Path]:
    """Every file of the build, its record included, less what a file browser leaves there."""
    return sorted(path for path in (root / APP).rglob("*") if path.is_file() and path.name not in IGNORED)


def outputs(root: Path) -> list[str]:
    folder = root / APP
    return sorted(path.relative_to(folder).as_posix() for path in built(root) if path.name != RECORD and path.parent.name != "__pycache__")


def differences(root: Path) -> list[str]:
    """What differs between the build's record and the files now; empty when the build is current."""
    rules = _rules(root)
    try:
        record = json.loads((root / APP / RECORD).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{APP}/{RECORD} is missing or cannot be read"]
    try:
        now = {"inputs": {path: _hash(root / path, rules) for path in inputs(root, rules)},
               "outputs": {path: _hash(root / APP / path, rules) for path in outputs(root)}}
    except ValueError as unknown:
        return [str(unknown)]
    found = [] if record.get("rules") == _hash(root / RULES, rules) else [f"{RULES} changed"]
    for kind in ("inputs", "outputs"):
        recorded, current = record.get(kind, {}), now[kind]
        found += [f"{kind[:-1]} {path} changed" for path in sorted(recorded.keys() & current.keys()) if recorded[path] != current[path]]
        found += [f"{kind[:-1]} {path} is not in the record" for path in sorted(current.keys() - recorded.keys())]
        found += [f"{kind[:-1]} {path} is missing" for path in sorted(recorded.keys() - current.keys())]
    return found


def check(root: Path) -> str:
    """"" when the build is current; otherwise what differs, and the command that rebuilds it."""
    found = differences(root)
    return f"the built web app is not current ({'; '.join(found)}): run {REBUILD}" if found else ""


def test_the_committed_build_is_current():
    assert check(REPOSITORY) == ""


def test_the_page_has_no_margin_around_the_app():
    """The app is at least the window's height, so the browser's own margin around `body` would make every page scroll. The rule is
    the local app's: the library is also used inside other sites' pages, where a rule for `body` would change the whole site."""
    body = re.compile(r"(?:^|[},/\s])body\s*(?:,[^{}]*)?\{([^}]*)\}")
    page = (REPOSITORY / APP / "index.html").read_text(encoding="utf-8")
    linked = re.findall(r'href="/(assets/[^"]+\.css)"', page)
    rules = [rule for path in linked for rule in body.findall((REPOSITORY / APP / path).read_text(encoding="utf-8"))]
    assert any(re.search(r"(?:^|;)\s*margin:\s*0\s*(?:;|$)", rule) for rule in rules), f"no `body` rule without a margin in {linked}"
    assert not body.findall((REPOSITORY / "web/library/src/styles.css").read_text(encoding="utf-8"))


# Criterion 9: the failing and passing cases, in copies.

def _git(root: Path, *arguments: str) -> None:
    subprocess.run(["git", "-C", str(root), *arguments], capture_output=True, check=True)


@pytest.fixture
def copy(tmp_path) -> Path:
    """The inputs, the rules and the build, copied into a Git repository of their own, everything added."""
    root = tmp_path / "copy"
    rules = _rules(REPOSITORY)
    look = [f"web/library/look/{name}" for name in ("look.css", "look.json", "mark.svg")]  # left out of the inputs, but tracked
    for path in [*inputs(REPOSITORY, rules), *look, *(f"{APP}/{name}" for name in [*outputs(REPOSITORY), RECORD])]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY / path, root / path)
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    assert check(root) == ""
    return root


def _add(root: Path, path: str, text: str = "x\n") -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")
    _git(root, "add", path)


def _change(root: Path, path: str) -> None:
    with open(root / path, "ab") as file:
        file.write(b"\n// changed\n")


def _listed_output(root: Path, ending: str) -> str:
    return next(path for path in outputs(root) if path.endswith(ending))


@pytest.mark.parametrize("case, expected", [
    ("a file in web/library/src changed", "input web/library/src/index.ts changed"),
    ("a file added under web/local-app", "input web/local-app/src/added.ts is not in the record"),
    ("the root package-lock.json changed", "input package-lock.json changed"),
    ("a file in the build changed", "output index.html changed"),
    ("a file added to the build", "output assets/added.js is not in the record"),
    ("a listed input removed", "input web/library/src/index.ts is missing"),
    ("a listed output removed", "output assets/index-"),
    ("an input of an unknown kind", "web/local-app/notes.xyz is an input of a kind the build does not know (.xyz)"),
    ("the rules changed", f"{RULES} changed"),
])
def test_a_build_older_than_its_sources_fails_naming_the_command(copy, case, expected):
    if case == "a file in web/library/src changed":
        _change(copy, "web/library/src/index.ts")
    elif case == "a file added under web/local-app":
        _add(copy, "web/local-app/src/added.ts")
    elif case == "the root package-lock.json changed":
        (copy / "package-lock.json").write_text((copy / "package-lock.json").read_text(encoding="utf-8").replace("{", "{ ", 1), encoding="utf-8")
    elif case == "a file in the build changed":
        _change(copy, f"{APP}/index.html")
    elif case == "a file added to the build":
        _add(copy, f"{APP}/assets/added.js")
    elif case == "a listed input removed":
        (copy / "web/library/src/index.ts").unlink()
    elif case == "a listed output removed":
        (copy / APP / _listed_output(copy, ".js")).unlink()
    elif case == "an input of an unknown kind":
        _add(copy, "web/local-app/notes.xyz")
    else:
        rules = copy / RULES
        rules.write_text(rules.read_text(encoding="utf-8").replace('".yml"]', '".yml", ".yaml"]'), encoding="utf-8")
    found = check(copy)
    assert expected in found and found.endswith(f"run {REBUILD}")


def test_line_endings_do_not_count(copy):
    path = copy / "web/library/src/index.ts"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert b"\r\n" in path.read_bytes() and check(copy) == ""


def test_an_untracked_file_is_not_an_input(copy):
    (copy / "web/local-app/src/scratch.ts").write_text("export {};\n", encoding="utf-8")
    assert check(copy) == ""


def test_the_look_is_not_an_input(copy):
    path = copy / "web/library/look/look.css"
    path.write_text(path.read_text(encoding="utf-8").replace("#17211E", "#102030"), encoding="utf-8")
    assert check(copy) == ""


# Criterion 8: a look change needs only Python.

def _no_node(tmp_path: Path) -> dict:
    """The environment of a program with no node and no npm on its PATH: the PATH is one empty folder."""
    empty = tmp_path / "no-node"
    empty.mkdir()
    return {**os.environ, "PATH": str(empty)}


def test_a_look_change_needs_no_node_and_no_rebuild(tmp_path):
    copy = tmp_path / "package"
    shutil.copytree(REPOSITORY / "leafpeek", copy / "leafpeek", ignore=shutil.ignore_patterns("__pycache__"))
    (copy / "docs").mkdir()
    for name in ("pyproject.toml", "docs/look.md"):  # the look's build runs only in a copy of the repository, which has both
        shutil.copyfile(REPOSITORY / name, copy / name)
    look_json = copy / "leafpeek/look/look.json"
    look_json.write_text(look_json.read_text(encoding="utf-8").replace('"#17211E"', '"#102030"', 1), encoding="utf-8")
    environment = {**_no_node(tmp_path), "PYTHONPATH": str(copy), "LEAFPEEK_DATA": str(tmp_path / "data")}
    built = subprocess.run([sys.executable, "-m", "leafpeek.look.build"], cwd=copy, env=environment, capture_output=True, text=True,
                           encoding="utf-8", timeout=60)
    assert built.returncode == 0, built.stderr
    assert "#102030" in (copy / "leafpeek/look/look.css").read_text(encoding="utf-8")

    compared = filecmp.dircmp(REPOSITORY / APP, copy / APP)
    def same(found: filecmp.dircmp) -> bool:
        _, mismatched, errors = filecmp.cmpfiles(found.left, found.right, found.common_files, shallow=False)
        return (not found.left_only and not found.right_only and not mismatched and not errors
                and all(same(sub) for sub in found.subdirs.values()))
    assert same(compared)

    program = ("import sys, leafpeek\n"
               "from leafpeek.engine.inputs import PushInput\n"
               "from leafpeek.host import web_page\n"
               "print(leafpeek.__file__, flush=True)\n"
               "server = web_page.listen(0)\n"
               "web_page.start(server, leafpeek.Host(PushInput(), sys.argv[1]))\n"
               "sys.stdout.flush()\n"
               "sys.stdin.read()\n"
               "server.shutdown()\n"
               "server.server_close()\n")
    child = subprocess.Popen([sys.executable, "-c", program, str(tmp_path / "player")], cwd=copy, env=environment,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    try:
        assert Path(child.stdout.readline().strip()).is_relative_to(copy)
        port = child.stdout.readline().strip().rsplit(":", 1)[1]
        asked = urllib.request.Request(f"http://127.0.0.1:{port}/look.css", headers={"Host": f"127.0.0.1:{port}"})
        with urllib.request.urlopen(asked, timeout=10) as answer:
            assert "--canopy: #102030;" in answer.read().decode("utf-8")
    finally:
        child.stdin.close()
        assert child.wait(timeout=30) == 0, "the server program ended cleanly once its input closed"


# Criterion 11: the build's size, and the package taking all of it.

def test_the_build_is_at_most_600_kb():
    total = sum(path.stat().st_size for path in built(REPOSITORY))
    assert 0 < total <= MOST_BYTES, f"the built web app is {total:,} bytes; the limit is {MOST_BYTES:,}"


def test_files_a_file_browser_leaves_in_the_build_are_not_part_of_it(copy):
    """Review round 1, finding 7: Finder's .DS_Store and Windows Explorer's Thumbs.db are not outputs and are not counted."""
    for name in (".DS_Store", "assets/.DS_Store", "Thumbs.db"):
        (copy / APP / name).write_bytes(b"\0" * 1000)
    assert check(copy) == ""
    assert not [path for path in built(copy) if path.name in IGNORED] and [path.name for path in built(copy)]


def test_the_package_takes_every_file_of_the_build():
    """setuptools takes each package-data pattern as a glob from the package's folder, so the same globs are used here."""
    package = REPOSITORY / "leafpeek"
    patterns = tomllib.loads((REPOSITORY / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]["leafpeek"]
    taken = {path for pattern in patterns for path in package.glob(pattern) if path.is_file()}
    files = set(built(REPOSITORY))
    assert files and sorted(path.relative_to(package).as_posix() for path in files - taken) == []
