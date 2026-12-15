"""LeafPeek runs on the oldest Python that pyproject.toml's `requires-python` allows (3.13; work item
leafpeek.work/2026-12-12-leafpeek-runs-on-python-3-11-as-pyproject-says-browser-check-py-s-f-string-parses-only-on-3-12-and-newer).

The tests run on a newer Python, which accepts code the oldest refuses. So every tracked Python file is compiled with a real
Python of that version, found on this computer and never installed by the test; and every file imports `annotations` from
`__future__`, since an annotation naming something defined further down the file is refused before 3.14 only when the module
is imported, which compiling doesn't show. Library calls newer than the oldest are found only by running the whole suite on
it.
"""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
import sys
import tomllib
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_REQUIRED = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["requires-python"]
_FORM = re.fullmatch(r">=(\d+)\.(\d+)", _REQUIRED)
assert _FORM, f"pyproject.toml's requires-python is {_REQUIRED!r}; this test reads only the form '>=X.Y'"
OLDEST: tuple[int, int] = (int(_FORM[1]), int(_FORM[2]))
VERSION = f"{OLDEST[0]}.{OLDEST[1]}"
INSTALL = f"no Python {VERSION}: run `uv python install {VERSION}`"
LOOKED_FOR = (f"no Python {VERSION} found (the Python running the tests, `uv python find {VERSION}`, python{VERSION} on the PATH)"
              " and no uv")
# Compiles each path read from standard input, one a line, and prints `path:line: message` for each that it refuses.
COMPILE = """
import sys
for path in sys.stdin.read().splitlines():
    try:
        compile(open(path, encoding="utf-8").read(), path, "exec")
    except SyntaxError as error:
        print(f"{path}:{error.lineno}: {error.msg}")
"""


def tracked_python_files() -> list[str]:
    """Every Python file git tracks, and every new one it would (not ignored), so that a file is checked before its commit."""
    found = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.py"], cwd=ROOT,
                           capture_output=True, check=True)
    return [name for name in found.stdout.decode("utf-8").split("\0") if name]


def _is_oldest(python: str, run) -> bool:
    answer = run([python, "--version"], capture_output=True, text=True, encoding="utf-8", timeout=30)
    return answer.returncode == 0 and (answer.stdout + answer.stderr).strip().startswith(f"Python {VERSION}.")


def find_oldest_python(running: str = sys.executable, version: tuple = tuple(sys.version_info[:2]), which=shutil.which,
                       run=subprocess.run) -> tuple[str | None, bool]:
    """A Python of the oldest version to compile with, and whether uv is on the PATH: the Python running the tests when it is
    that version, else uv's, else python<version> on the PATH. Nothing is ever installed."""
    if version == OLDEST:
        return running, which("uv") is not None
    uv = which("uv")
    if uv is not None:
        found = run([uv, "python", "find", VERSION], capture_output=True, text=True, encoding="utf-8", timeout=60)
        path = found.stdout.strip()
        if found.returncode == 0 and path and _is_oldest(path, run):
            return path, True
    other = which(f"python{VERSION}")
    if other is not None and _is_oldest(other, run):
        return other, uv is not None
    return None, uv is not None


def compile_errors(python: str, files: list[str]) -> list[str]:
    done = subprocess.run([python, "-X", "utf8", "-c", COMPILE], cwd=ROOT, input="\n".join(files), capture_output=True, text=True,
                          encoding="utf-8", timeout=120)
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()


def check_compiles(found: tuple[str | None, bool], files: list[str]) -> None:
    python, uv = found
    if python is None:
        if uv:
            pytest.fail(INSTALL)
        warnings.warn(LOOKED_FOR)
        pytest.skip(LOOKED_FOR)
    errors = compile_errors(python, files)
    assert not errors, f"Python {VERSION} can't compile:\n" + "\n".join(errors)


def test_every_file_compiles_with_the_oldest_python():
    files = tracked_python_files()
    assert files, "git ls-files found no Python file"
    check_compiles(find_oldest_python(), files)


class _Answer:
    def __init__(self, returncode: int, stdout: str = "", stderr: str = "") -> None:
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _runner(uv_finds: str | None, versions: dict[str, str]):
    def run(command, **_):
        if command[1:] == ["python", "find", VERSION]:
            return _Answer(0, uv_finds + "\n") if uv_finds else _Answer(2, "", "error: no interpreter found")
        if command[1:] == ["--version"]:
            return _Answer(0, versions.get(command[0], "Python 3.14.0") + "\n")
        raise AssertionError(f"unexpected command {command}")
    return run


@pytest.mark.parametrize("version, on_path, uv_finds, expected", [
    (OLDEST, {}, None, ("running", False)),
    ((3, 99), {"uv": "uv"}, "uv-old", ("uv-old", True)),
    ((3, 99), {f"python{VERSION}": "path-old"}, None, ("path-old", False)),
    ((3, 99), {"uv": "uv", f"python{VERSION}": "path-old"}, None, ("path-old", True)),  # uv has none, the PATH has one
    ((3, 99), {"uv": "uv"}, None, (None, True)),
    ((3, 99), {}, None, (None, False)),
])
def test_the_search_finds_the_oldest_in_order_and_says_whether_uv_is_there(version, on_path, uv_finds, expected):
    run = _runner(uv_finds, {"uv-old": f"Python {VERSION}.18", "path-old": f"Python {VERSION}.9"})
    assert find_oldest_python("running", version, on_path.get, run) == expected


def test_a_python_of_another_version_is_not_taken():
    run = _runner("uv-other", {"uv-other": f"Python {OLDEST[0]}.{OLDEST[1] - 1}.1"})  # one minor version older
    assert find_oldest_python("running", (3, 99), {"uv": "uv"}.get, run) == (None, True)


def test_uv_without_the_oldest_fails_and_asks_for_it():
    with pytest.raises(pytest.fail.Exception, match=f"uv python install {VERSION}"):
        check_compiles((None, True), [])


EXCEPT = {"tests/fixtures/rules/forbidden_example.py": "a test checks the line numbers of its forbidden names",
          "tests/plugins/kill_counter_rows/main.py": "docs/plugins.md shows it as a plugin's author writes it, and a test keeps them equal",
          "tests/plugins/parts_example/main.py": "docs/plugins.md shows it as a plugin's author writes it, and a test keeps them equal"}


def _imports_annotations(tree: ast.Module) -> bool:
    body = tree.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
        body = body[1:]  # the docstring
    found = False
    for statement in body:  # a future import may only follow the docstring and other future imports
        if not (isinstance(statement, ast.ImportFrom) and statement.module == "__future__"):
            # A string straight after it is a docstring written below the import: Python then gives the module none.
            return found and not (isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
                                  and isinstance(statement.value.value, str))
        found = found or any(alias.name == "annotations" for alias in statement.names)
    return found


def missing_future_import(root: Path, files: list[str]) -> list[str]:
    return [name for name in files if not _imports_annotations(ast.parse((root / name).read_text(encoding="utf-8")))]


def test_every_file_imports_annotations_from_the_future():
    assert missing_future_import(ROOT, tracked_python_files()) == sorted(EXCEPT)
    assert all((ROOT / name).is_file() for name in EXCEPT)


def test_a_file_without_the_import_is_named(tmp_path):
    (tmp_path / "with.py").write_text('"""Doc."""\n\nfrom __future__ import annotations\n\nimport os\n', encoding="utf-8")
    (tmp_path / "without.py").write_text('"""Doc."""\n\nimport os\n', encoding="utf-8")
    (tmp_path / "late.py").write_text("import os\nfrom __future__ import annotations\n", encoding="utf-8")  # not valid, but parses
    (tmp_path / "above.py").write_text('from __future__ import annotations\n\n"""Doc."""\n', encoding="utf-8")  # no docstring
    (tmp_path / "alone.py").write_text("from __future__ import annotations\n", encoding="utf-8")  # an empty __init__.py
    assert missing_future_import(tmp_path, ["with.py", "without.py", "late.py", "above.py", "alone.py"]) == [
        "without.py", "late.py", "above.py"]


def test_no_uv_and_no_oldest_skips_with_a_warning():
    with pytest.warns(UserWarning, match=f"no Python {VERSION} found"), pytest.raises(pytest.skip.Exception):
        check_compiles((None, False), [])
