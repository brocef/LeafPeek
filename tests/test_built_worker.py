"""LeafPeek's reader for a web page, in Python (web/library/reader/worker.js) and in Rust (web/library/reader-rust/worker.js), is built from its sources as they are now. Checked with no Node: the file begins with the
checksum of the build's configuration (web/local-app/reader/worker.config.ts), of each source that the build put in it, and of the rest of itself."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[1]
WORKER = REPOSITORY / "web/library/reader/worker.js"
IN_RUST = REPOSITORY / "web/library/reader-rust/worker.js"
# Each worker with its own first source, and what it may load, which lies beside it.
WORKERS = pytest.mark.parametrize(("worker", "first", "loads"), [(WORKER, "worker.ts", ["${here}pyodide.mjs", "${here}leafpeek.zip"]), (IN_RUST, "rust-worker.ts", ["${here}leafpeek.wasm"])],
                                  ids=["Python", "Rust"])
ITSELF = "the rest of this file"


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()  # reading a file as text made its line ends LF


def differences(built: str, read) -> list[str]:
    """What the build is not made of any more, by name. `read` gives a source's text by its path in the repository."""
    told = dict(reversed(line) for line in re.findall(r"^// ([0-9a-f]{64}) (.+)$", built, re.MULTILINE))
    rest = built.split(f" {ITSELF}\n", 1)[-1]
    return [name for name, checksum in told.items() if checksum != _checksum(rest if name == ITSELF else read(name))]


def _source(name: str) -> str:
    return (REPOSITORY / name).read_text(encoding="utf-8") if (REPOSITORY / name).is_file() else ""


@WORKERS
def test_the_worker_is_built_from_its_sources_as_they_are_now(worker, first, loads):
    built = worker.read_text(encoding="utf-8")
    assert f" {ITSELF}\n" in built and f" web/library/src/reader/{first}\n" in built and " web/library/src/reader/work.ts\n" in built and " web/library/src/share/newest.ts\n" in built
    assert " web/local-app/reader/worker.config.ts\n" in built
    assert differences(built, _source) == [], "run npm run build:app, which builds the worker first (npm run build:reader)"


@pytest.mark.parametrize("name", ["web/library/src/reader/pace.ts", "web/library/src/share/newest.ts", "web/local-app/reader/worker.config.ts"])
def test_a_changed_source_is_found(name):
    assert differences(WORKER.read_text(encoding="utf-8"), lambda path: _source(path) + ("//" if path == name else "")) == [name]


def test_a_change_by_hand_is_found():
    assert differences(WORKER.read_text(encoding="utf-8") + "\n", _source) == [ITSELF]


@WORKERS
def test_the_worker_is_one_file_that_loads_nothing_but_what_lies_beside_it(worker, first, loads):
    built = worker.read_text(encoding="utf-8")
    assert [path.name for path in worker.parent.iterdir()] == ["worker.js"]
    assert not re.search(r"^\s*(import|export)\b(?!\()", built, re.MULTILINE)
    # The browser's own database is allowed: what plugins keep lies there (web/library/src/reader/store.ts), and nothing leaves the computer by it.
    assert not re.search(r"https?://|WebSocket|XMLHttpRequest|sendBeacon", built)
    assert re.findall(r"\b(?:import|fetch)\([^`)]*`(.*?)`", built) == loads
    assert not re.search(r"\beval\(|new Function\(", built)
