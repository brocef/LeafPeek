"""The command that gives out the small page of the reader (tools/reader_page.py): its fixed files, their types and policies, and that it takes nothing.
tests/test_reader_page_in_browser.py opens the page in a browser."""

from __future__ import annotations

import http.client
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import build_reader  # noqa: E402
import reader_page  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

READER = {"worker.js": b"// the reader\n", "pyodide.mjs": b"// python\n", "pyodide.asm.wasm": b"\0asm", "packages.json": b"[]", "licences.txt": "© text".encode()}


@pytest.fixture
def page(tmp_path):
    folder = tmp_path / "page"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_bytes(b"<!doctype html>")
    (folder / "assets/index-1.js").write_bytes(b"// the page")
    return folder


@pytest.fixture
def ask(page):
    server = quiet_server.bound(0, reader_page.handler(reader_page.everything(page, "1-0", READER)))
    serving = threading.Thread(target=server.serve_forever)
    serving.start()

    def asked(path, method="GET", host=None):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
        try:
            connection.request(method, path, headers={"Host": host} if host else {})
            answer = connection.getresponse()
            return answer.status, dict(answer.getheaders()), answer.read()
        finally:
            connection.close()

    asked.host = f"127.0.0.1:{server.server_port}"
    yield asked
    server.shutdown()
    serving.join()
    server.server_close()


def test_it_gives_out_the_page_the_reader_s_files_and_which_worker_to_start(ask):
    status, headers, body = ask("/")
    assert (status, headers["Content-Type"], body) == (200, "text/html; charset=utf-8", b"<!doctype html>")
    assert "default-src 'none'" in headers["Content-Security-Policy"] and "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assert ask("/reader.json")[2] == b'{"worker": "reader/1-0/worker.js"}'
    assert ask("/assets/index-1.js")[1]["Content-Type"].startswith("text/javascript")
    assert ask("/reader/1-0/pyodide.asm.wasm")[1]["Content-Type"] == "application/wasm"


def test_the_licences_and_the_list_of_parts_are_shown_and_not_downloaded(ask):
    _, headers, body = ask("/reader/1-0/licences.txt")
    assert (headers["Content-Type"], body.decode("utf-8")) == ("text/plain; charset=utf-8", "© text")
    assert ask("/reader/1-0/packages.json")[1]["Content-Type"] == "application/json"


def test_the_worker_may_load_only_what_lies_beside_it(ask):
    only = f"{ask.host}/reader/1-0/"
    assert ask("/reader/1-0/worker.js")[1]["Content-Security-Policy"] == f"default-src 'none'; script-src {only} 'wasm-unsafe-eval'; connect-src {only}"


def test_browsers_keep_only_what_never_changes_under_its_address(ask):
    kept = {path: "immutable" in ask(path)[1]["Cache-Control"] for path in ("/", "/reader.json", "/reader/1-0/worker.js", "/reader/1-0/pyodide.asm.wasm")}
    assert kept == {"/": False, "/reader.json": False, "/reader/1-0/worker.js": False, "/reader/1-0/pyodide.asm.wasm": True}


@pytest.mark.parametrize("path", ["/other", "/../pyproject.toml", "/reader/1-0/", "/assets/../index.html", "/index.html?a=1"])
def test_no_other_address_gives_anything(ask, path):
    assert ask(path)[0] == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_it_takes_nothing(ask, method):
    assert ask("/", method)[0] == 501


def test_a_site_that_reaches_it_by_another_name_gets_nothing(ask):
    status, _, body = ask("/", host="somewhere.example")
    assert status == 403 and b"<!doctype" not in body


def test_everything_can_be_written_into_a_new_folder_and_over_no_other(page, tmp_path):
    files = reader_page.everything(page, "1-0", READER)
    reader_page.put(files, tmp_path / "site")
    assert {path.relative_to(tmp_path / "site").as_posix(): path.read_bytes() for path in (tmp_path / "site").rglob("*") if path.is_file()} == files
    with pytest.raises(build_reader.Stop, match="is not empty"):
        reader_page.put(files, tmp_path / "site")


def test_a_page_that_is_not_built_is_told_before_anything_is_fetched(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(reader_page, "PAGE", tmp_path)
    monkeypatch.setattr(build_reader, "fetch", lambda *_: pytest.fail("fetched"))
    assert reader_page.main([]) == 1
    assert "npm run build:reader-page" in capsys.readouterr().err
