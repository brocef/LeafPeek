"""What a test says when a page in a real browser gives no answer (tests/page_answers.py): shown with small pages that are broken on purpose, without Python in the browser.

This needs a Chromium: where there is none, the test is skipped and says what to do."""

from __future__ import annotations

import json
import re
import urllib.request

import pytest
from page_answers import given_out
from test_reader_in_browser import chromium_or_skip
from waiting import until

LIMIT = 60  # seconds. Only a page that hangs has another one, and it has told by then that it hangs
SAYS = 'const says = (what) => fetch("/told", { method: "POST", body: JSON.stringify(what) });\n'


def what_is_said(folder, script, then=lambda browser: None, limit=LIMIT):
    """What the test says of the second visit of a page with this script, which first tells that it is there. `then` gets its browser after that."""
    files = {"index.html": b'<!doctype html><script src="/tells.js"></script><script type="module" src="/page.js"></script>', "page.js": (SAYS + 'await says("there");').encode()}
    program = chromium_or_skip()
    with given_out(files) as page:
        with page.visit(program, folder / "profile"):
            assert page.get(timeout=LIMIT) == ("/told", "there")
        if script is None:
            del files["page.js"]
        else:
            files["page.js"] = (SAYS + script).encode()
        with page.visit(program, folder / "profile") as browser:
            if script is not None:
                assert page.get(timeout=LIMIT) == ("/told", "there")
            then(browser)
            with pytest.raises(pytest.fail.Exception) as failed:
                page.get(timeout=limit)
    print(failed.value)
    assert (folder / "browser-2.log").is_file()
    return str(failed.value)


def test_a_page_that_hangs_is_told_with_its_last_step_after_the_limit(tmp_path):
    said = what_is_said(tmp_path, 'await step("the first"); await step("the second"); await says("there"); await new Promise(() => {});', limit=0.5)
    assert said.startswith("Visit 2: the page gave no answer within 0.5 seconds.\n")
    assert re.search(r"^Its last step: the second \(number 2, \d+\.\d s after the browser's start\)$", said, re.M)
    assert re.search(r"^Before it:\n  \d+\.\d s the first$", said, re.M)
    assert re.search(r"^The browser: still ran, \d+\.\d s after its start$", said, re.M)


@pytest.mark.parametrize("script, error", [
    ('await step("begins"); await says("there"); setTimeout(() => { throw new Error("nobody catches this"); });', "nobody catches this"),
    ('await step("begins"); await says("there"); void Promise.reject(new Error("nobody waits for this"));', "nobody waits for this"),
    (None, "/page.js could not be loaded"),
    ('await step("begins"); await says("there"); await fetch("/failed", { method: "POST", body: JSON.stringify("caught by the page") });', "caught by the page"),
], ids=["an error", "a rejected promise", "no script", "the page's own"])
def test_an_error_in_the_page_is_told_at_once(tmp_path, script, error):
    said = what_is_said(tmp_path, script)
    assert said.startswith("Visit 2: ") and error in said.split("\n")[0] and "no answer within" not in said
    assert ("Its last step: begins (number 1, " if script else "It told no step.") in said and "The browser: still ran" in said


def test_a_browser_that_ends_is_told_at_once_with_what_it_wrote(tmp_path):
    def killed(browser):
        until(lambda: b"a word for the log" in (tmp_path / "browser-2.log").read_bytes(), LIMIT, "the browser did not write the page's word into its file, for which nothing signals")
        browser.kill()

    said = what_is_said(tmp_path, 'await step("begins"); console.warn("a word for the log"); await says("there"); await new Promise(() => {});', then=killed)
    assert said.startswith("Visit 2: the browser ended before the page's answer.\n") and "no answer within" not in said
    assert "Its last step: begins (number 1, " in said and re.search(r"^The browser: ended with exit code -?\d+$", said, re.M)
    assert re.search(r"browser-2\.log:\n(.*\n)*.*a word for the log", said)


def test_a_late_step_of_the_visit_before_is_not_taken_for_this_one_s(tmp_path):
    def late(browser):
        body = json.dumps({"visit": 1, "number": 99, "what": "a late one"}).encode()
        urllib.request.urlopen(urllib.request.Request(address[0] + "step", body), timeout=10).close()

    address, program = [], chromium_or_skip()
    with given_out({"index.html": b'<!doctype html><script src="/tells.js"></script><script type="module" src="/page.js"></script>', "page.js": (SAYS + 'await step("mine"); await says("there");').encode()}) as page:
        address.append(page.address)
        for _ in range(2):
            with page.visit(program, tmp_path / "profile") as browser:
                page.get(timeout=LIMIT)
                late(browser)
                with pytest.raises(pytest.fail.Exception) as failed:
                    page.get(timeout=0.1)
    said = str(failed.value)
    assert said.startswith("Visit 2: ") and "Its last step: mine (number 1, " in said and "a late one" not in said
