# Implement round 1

Branch `localhost`, worktree `.claude/worktrees/localhost` on the Windows PC, rebased onto `origin/main` at 44c067de.
Merging into main is left to whoever moves the item on.

## What was done

1. **The tests, seen to fail** (plan step 1).
   - `tests/test_quiet_server.py` (new): `own_host` and `own_post` with given strings, including every rebinding pair
     (each refused `Host` with `http://` + itself as its `Origin`), the mixed pairs, and `Origin`s that differ in scheme,
     case of `http://`, a trailing `/` or the port.
   - `tests/test_web_page.py`: `REFUSED_NAMES`, `MIXED` and `named()` beside `refused_before_the_body`, and three tests:
     the page as localhost (`/`, `/view`, `/look.css`, `LocalHost`, and a `/send` taken by a stand-in for `host.send`),
     every other name refused (GET and the rebinding POST), and the mixed and missing `Origin`s refused.
   - `tests/test_browser_check.py` and `tests/test_browser_share.py`: the same three each, for `/picture`. A picture is
     taken as localhost: the check keeps a result, and the share gives it to `latest` through 127.0.0.1. The share's
     refusal tests lower `WAIT` to 0.1 s, since how long `latest` waits before its 204 is not what they test.
   - Refused POSTs go through `refused_before_the_body` (no body).
   - Run on `origin/main`'s code, on Windows: `test_quiet_server.py` stopped at collection (`ImportError: cannot import
     name 'own_host' from 'leafpeek.host.quiet_server'`). Of the other three files' new tests, 3 failed and 27 passed. The
     3 were the "as localhost" tests, each with `assert 403 == 200`. The 27 refusal cases passed, as the plan expected:
     today every one of those names is refused.
2. **The rule** (plan step 2). `leafpeek/host/quiet_server.py`: `OWN_NAMES`, `own_host` and `own_post` as the plan
   gives them. The page's server, `browser-check`'s and `browser-share`'s `_own` use `own_host`, and their `do_POST` use
   `own_post`, all with `self.server.server_port`. `web_page.Handler`'s docstring names the two names. What each prints and
   opens is unchanged (`127.0.0.1`).
3. **Documentation Sync** (step 3).
   - `docs/displays.md`: the paragraph on the two names after the one on `/send`, and "their pages open at `localhost`
     too" in the browser tools' section.
   - `docs/capabilities/tools/plugins-web-page/description.md`: "(or http://localhost:8770)" and ", at either name".
   - The release note `docs/release-notes/upcoming/2026-12-17-leafpeek-s-own-page-answers-403-when-opened-as-localhost-instead-of-127-0-0-1.md`,
     under "Fixed".
   - The other rows were checked; none fires.

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path, in one process:

- `tests/test_quiet_server.py`, `tests/test_web_page.py`, `tests/test_browser_check.py`, `tests/test_browser_share.py` and
  `tests/test_host.py`: 231 passed, 1 skipped.
- **Break checks**, each on the new tests of the four files, each put back after (`git diff` of `quiet_server.py` shows
  only the change):
  1. `"localhost"` taken out of `OWN_NAMES`: 8 failed, all of them "as localhost" or the accepted cases of
     `test_quiet_server.py`.
  2. `own_host` made to take any name with the right port: 20 failed. Every server's and `test_quiet_server.py`'s
     refusal of `localhost.`, `app.localhost`, `[::1]` and `elsewhere.example` failed. Two names were still refused, by the
     port: `localhost` with none, and another port.
  3. `own_post` without its `own_host(host, port)` (the `Origin` rule alone): 27 failed. All 9 rebinding pairs in
     `test_quiet_server.py` and 6 on each of the three servers. The run took 3 min 11 s: each wrongly accepted POST waited
     out short-body's 10-second limit for a body that never came.
- **Headless Chrome 159 and Edge 159**, fresh profiles, against `leafpeek run` from this worktree (`LEAFPEEK_DATA` on a
  scratch folder): http://localhost:8770 and http://127.0.0.1:8770 each showed the app, titled "LeafPeek", with the
  Progression Tracker, Market Analyzer and Debugger named. Those names come from `/view`, so the app's own requests were
  answered at `localhost` too. Ctrl+Break stopped it with exit code 0 and no traceback.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run:** the full suite on Windows. It waits until after the owner's two-computer test; the Mac runs it at review.
  Criterion 7 (Safari) is the Mac's.

## What the plan or spec got wrong

Nothing.

## Records changed

- `leafpeek.capabilities/tools/plugins-web-page`: its description names http://localhost:8770 and "at either name", as
  capabilities.yaml declares.

## Rejections answered

None; this is the first round.
