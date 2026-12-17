"""The page's server answers as tests/web_cases/answers.json says. The web library's test (web/library/test/answers.test.ts) gives
the same answers to `PollingConnection` and checks what it makes of them, so the two sides cannot drift apart (the local web
app's spec, criterion 29). Both read the one file; there is no copy."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import leafpeek
from leafpeek.engine.inputs import PushInput
from leafpeek.host import web_page

CASES = json.loads((Path(__file__).parent / "web_cases" / "answers.json").read_text(encoding="utf-8"))["cases"]


@pytest.fixture(scope="module")
def port(tmp_path_factory):
    # Not started: `send` checks a message before it queues it, and the view is answered all the same.
    host = leafpeek.Host(PushInput(), tmp_path_factory.mktemp("answers"), local=True)
    server = web_page.listen(0)
    web_page.start(server, host)
    yield server.server_port
    server.shutdown()
    server.server_close()


def ask(port: int, request: dict) -> tuple[int, bytes]:
    headers = {"Origin": f"http://127.0.0.1:{port}"} if request["origin"] else {}
    body = request["body"].encode("utf-8") if request["method"] == "POST" else None
    asked = urllib.request.Request(f"http://127.0.0.1:{port}{request['path']}", body, headers, method=request["method"])
    try:
        with urllib.request.urlopen(asked, timeout=10) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_the_cases_cover_the_answers_the_page_meets():
    assert sorted(case["answer"]["status"] for case in CASES) == [200, 204, 400, 400, 403]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_the_server_answers_each_case_exactly(port, case):
    status, body = ask(port, case["request"])
    assert status == case["answer"]["status"]
    if case["answer"].get("json_object"):
        assert isinstance(json.loads(body), dict)
    else:
        assert body.decode("utf-8") == case["answer"]["body"]
