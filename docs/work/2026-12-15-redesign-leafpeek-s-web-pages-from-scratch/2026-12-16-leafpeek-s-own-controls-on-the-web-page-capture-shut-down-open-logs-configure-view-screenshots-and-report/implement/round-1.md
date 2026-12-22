# Round 1: LeafPeek's own controls on the web page

Built 2026-12-21 in the worktree `.claude/worktrees/web-controls`, branch `web-controls`. Merging is left to whoever moves the item on.

It answers no rejection. It first took in the ten decisions of the spec and plan review (comment 20261222T043008Z), in a commit of their
own before any code.

## What was done

| Step | Result |
|---|---|
| 1 | `leafpeek/host/own_controls.py`: checks what the page asks, opens logs and settings files, shuts down. `logs.where` refuses a name whose file would leave the logs folder |
| 2 | Capture from the page, with a wait and a cancel. Its captures have a note of their own, and the limit counts both notes |
| 3 | The page's server takes `control` messages from this computer only, adds `controls` to the view, and takes no message at all once LeafPeek is ending |
| 4 | `leafpeek run` carries out what is asked, and sets `stopping` before the host stops |
| 5 | `leafpeek browser-app` does the same. It used to close its server before the host stopped; now it closes it last |
| 6 | The Controls page, the file buttons under Settings, the report, the question before shutting down, and the sentences while and after |
| 7 | The Capture card |
| 8 | The documents, the release note and the records |

Each new test was seen failing first, except those that pin what already held: the refusals by `Host` and `Origin`, those of `Host.send` and
`leafpeek host-process`, the page's "not running" sentence, and that the page's sources use no browser dialog and no HTML from text. For
the server's checks, the code was broken on purpose: a control taken from any computer failed 6 tests, and a message answered 403 but
still acted on failed the test of other sites.

## Refusals tested through the real server

On a free port, with a stand-in opener, stand-in captures and a clock the test moves. After each, nothing was opened, captured, stopped or
given to the host.

- 12 pairs of `Host` and `Origin`, from this computer and from a listed one, each with all seven control messages: 403.
- A listed computer at the right address, at `127.0.0.1` as `Host`, and with `X-Forwarded-For` and three such headers: 400.
- Wrong shapes, and owners the host does not have, `../../../other` with that file there among them: 400.
- Every type of message once LeafPeek is shutting down: 400, and none reaches the host.
- A server given no controls: the host's own refusal.

## Test results

- 944 passed: the 19 Python test files the change touches or depends on, with `-n 2`.
- `npm test`: 478 passed in the library and 6 in the local app, with the type checks.
- `npm run check:next`: passed, in a copy of the tree.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- `leafpeek/platform/`, `pyproject.toml` and `package-lock.json` are unchanged.

The full suite was not run: the orchestrator runs it.

## What the plan or spec got wrong

- **The refusal in `logs.where` lists no letters.** Refusing a colon would have made Open logs on the overlay raise for a plugin whose
  folder on a Mac has one. It checks instead that the file is directly in the plugins' logs folder.
- **The question before shutting down** said "on this page and on the game", which is not so when nothing is drawn on the game.
- **From another computer, a lost connection** said that LeafPeek is not running, which that page cannot know. It now says that LeafPeek
  does not answer.
- **Keep it running stays enabled** while the connection is lost, as it only closes the question.
- **A view already on its way** when Shut down is taken does not count as "started again". The next one does.
- **The test of the whole command** in `tests/test_run.py` expected the old start line, so it changed too.
- **`npm run check:next` cannot run on linked packages**: Next.js follows no link out of its root.
- **The spec's example capture name** looked like a real one, and `tests/test_capture_names.py` failed on it.

## Records

New: `tools/web-page-controls`. Changed: `tools/plugins-web-page`, `tools/settings-window`, `tools/overlay`, `host/logs`,
`tools/browser-share/home-network`, and the taxonomy's `web-app`.

## Not done

- **Nobody has looked at the page in a browser.** The dedicated Claude browser was not connected. How it looks, its focus ring as drawn, and
  its width at 700 pixels wait for QA step 1.
- Everything under "Verification that tests cannot do" in the plan.
