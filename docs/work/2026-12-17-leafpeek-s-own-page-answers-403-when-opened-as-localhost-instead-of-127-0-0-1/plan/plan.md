# Plan: LeafPeek's pages open as localhost as well as 127.0.0.1

Built in the worktree `.claude/worktrees/localhost` on branch `localhost`, from `origin/main`, on Windows. Tests run with the
plain command from the worktree (`..\..\..\.venv\Scripts\pytest`).

Revised after the plan review of 2026-12-17 (REVISE): one function checks a POST's `Host` and `Origin` together, with the
rebinding pair refused on all three servers; the check's and the share's mixed and missing `Origin` cases; names in any
case; the `localhost` reader's 2 s on Windows; the `[::1]` risk; a stand-in for `host.send`.

## Files

| File | Change |
|---|---|
| `leafpeek/host/quiet_server.py` | `OWN_NAMES`, `own_host`, `own_post` (D4) |
| `leafpeek/host/web_page.py` | `_own` and `do_POST` use them (`:73-74`, `:127`) |
| `leafpeek/tools/browser_check.py` | the same (`:142-143`, `:157`) |
| `leafpeek/tools/browser_share.py` | the same (`:61-62`, `:92`) |
| `tests/test_quiet_server.py` | new: the two functions with given strings (criterion 4) |
| `tests/test_web_page.py` | the page as localhost, and the refusals (criteria 1 to 3); the shared lists of names |
| `tests/test_browser_check.py` | the same for the check |
| `tests/test_browser_share.py` | the same for the share |
| `docs/displays.md`, `docs/capabilities/tools/plugins-web-page/description.md`, a release note | criterion 5 |

## Step 1: the tests, seen to fail

**`tests/test_quiet_server.py`** (new). `from leafpeek.host.quiet_server import own_host, own_post`:

- `own_host(h, 8770)` is true for `"127.0.0.1:8770"`, `"localhost:8770"`, `"LocalHost:8770"`, `"LOCALHOST:8770"`.
- `own_host(h, 8770)` is false for `None`, `""`, `"localhost"`, `"localhost:8771"`, `"localhost:08770"`,
  `"localhost.:8770"`, `"app.localhost:8770"`, `"[::1]:8770"`, `"127.0.0.1"`, `"elsewhere.example:8770"`,
  `"localhost:8770 "`.
- `own_post(host, origin, 8770)` is true for (`"localhost:8770"`, `"http://localhost:8770"`), (`"127.0.0.1:8770"`,
  `"http://127.0.0.1:8770"`) and (`"LocalHost:8770"`, `"http://localhost:8770"`).
- `own_post(host, origin, 8770)` is false for:
  - the rebinding pairs: (`"elsewhere.example:8770"`, `"http://elsewhere.example:8770"`), and the same for every refused
    `Host` above (each with `"http://" + host` as its `Origin`);
  - the mixed pairs: (`"localhost:8770"`, `"http://127.0.0.1:8770"`) and (`"127.0.0.1:8770"`, `"http://localhost:8770"`);
  - (`"localhost:8770"`, each of `None`, `"null"`, `"https://localhost:8770"`, `"HTTP://localhost:8770"`,
    `"http://localhost:8770/"`, `"http://localhost:8771"`).

**Shared lists**, in `tests/test_web_page.py` beside `refused_before_the_body`, imported by the other two test files with it:

- `REFUSED_NAMES = ("localhost", "localhost.:{port}", "app.localhost:{port}", "[::1]:{port}", "localhost:{other}",
  "elsewhere.example:{port}")`, formatted with the server's port and another (`port + 1`).
- `MIXED = (("localhost:{port}", "http://127.0.0.1:{port}"), ("127.0.0.1:{port}", "http://localhost:{port}"),
  ("localhost:{port}", None))`.

**`tests/test_web_page.py`**, in the web app's section (it has `app` and `ask`):

- `test_the_page_opens_as_localhost_too(app, monkeypatch)`: with `Host: localhost:<port>`, `ask` of `/`, `/view` and
  `/look.css` gives 200, and `/` with `Host: LocalHost:<port>` too. With `host.send` replaced by a stand-in that records
  each message (`monkeypatch.setattr(host, "send", sent.append)`), a `turn` message posted to `/send` with `Host:
  localhost:<port>` and `Origin: http://localhost:<port>` (through `http.client`, the body sent) gives 204, and `sent`
  holds that message.
- `test_every_other_name_is_refused(app, name)`, parametrized over `REFUSED_NAMES`: `ask(port, "/", Host=name)` gives 403,
  and `refused_before_the_body(address, "/send", name, "http://" + name, 2)` gives 403 (the rebinding pair).
- `test_an_origin_that_does_not_match_its_host_is_refused(app, pair)`, parametrized over `MIXED`: `refused_before_the_body`
  gives 403.

**`tests/test_browser_check.py`** and **`tests/test_browser_share.py`**, beside each file's
`test_the_page_is_served_only_to_its_own_address`:

- `test_the_page_and_a_picture_are_taken_as_localhost(check|share)`: `GET /` with `Host: localhost:<port>` gives 200, and
  with `LocalHost:<port>` too; a picture posted to `/picture` with `Host: localhost:<port>` and `Origin:
  http://localhost:<port>` is taken (the check: 200 and a result kept; the share: 204, and `latest(share)`, through
  `127.0.0.1`, then gives it).
- `test_every_other_name_is_refused(check|share, name)`, over `REFUSED_NAMES`: `GET /` gives 403, and
  `refused_before_the_body(address, "/picture", name, "http://" + name, len(png))` gives 403.
- `test_an_origin_that_does_not_match_its_host_is_refused(check|share, pair)`, over `MIXED`, through
  `refused_before_the_body` to `/picture`: 403, and nothing kept or taken.

**Done when:** on `origin/main`'s code, `test_quiet_server.py` fails on its import, and each "as localhost" test fails with
403. The refusal tests pass already (today every one of those names is refused); they guard D1 and D2 in step 2. Copy the
failures into the implement round. Not committed alone: step 2 follows in the same commit.

## Step 2: the rule, in one place

**`leafpeek/host/quiet_server.py`:**

```python
OWN_NAMES = ("127.0.0.1", "localhost")  # this computer's names a page may be opened at, in any case (spec D1)


def own_host(host: str | None, port: int) -> bool:
    """Whether a request's `Host` is one of this computer's own names with the server's own port: what keeps other web sites
    from reaching the server through a name of theirs that points at this computer. The name is compared in any case; the
    port exactly."""
    name, colon, sent_port = (host or "").rpartition(":")
    return bool(colon) and name.lower() in OWN_NAMES and sent_port == str(port)


def own_post(host: str | None, origin: str | None, port: int) -> bool:
    """Whether a POST comes from one of the server's own pages: its `Host` is the server's own (`own_host`), and its
    `Origin` is the page that same `Host` names. Both are checked here together: an `Origin` that only matches its `Host`
    would let a rebinding pair through (`evil.example:8770` with `http://evil.example:8770`)."""
    return (own_host(host, port) and origin is not None and origin.startswith("http://")
            and origin.removeprefix("http://").lower() == host.lower())
```

**The servers:**

- `web_page.py`: `_own` returns `own_host(self.headers.get("Host"), self.server.server_port)`; `do_POST` refuses unless
  `own_post(self.headers.get("Host"), self.headers.get("Origin"), self.server.server_port)`.
- `browser_check.py` and `browser_share.py`: the same, with `self.server.server_port` (the check's and the share's
  `address` stay `127.0.0.1:<port>` for what they print, open and read).
- `web_page.Handler`'s docstring adds that the page answers to `127.0.0.1` and `localhost`.

**Done when:** every test of step 1 passes, and the whole of `tests/test_web_page.py`, `tests/test_browser_check.py`,
`tests/test_browser_share.py`, `tests/test_host.py` and `tests/test_quiet_server.py` passes (the existing refusal tests
unchanged). Then three break checks, each put back after:

- `"localhost"` taken out of `OWN_NAMES`: the "as localhost" tests fail;
- `own_host` made to accept any name ending in `:<port>`: the refusal tests fail;
- `own_post`'s `own_host(host, port) and` dropped (the `Origin` rule alone): the rebinding-pair cases fail, in
  `test_quiet_server.py` and on all three servers.

Commit steps 1 and 2 together.

## Step 3: documentation sync (one block)

| Entry | Fires? | What to do |
|---|---|---|
| `docs/displays.md` [Public-Display-API] | yes | After the paragraph on what `/send` answers, add: "The page answers at http://127.0.0.1:8770 and at http://localhost:8770, the two names that always mean this computer. Any other name, even one that points at this computer, is refused (403), so that no other web site can reach the page through a name of its own; a message to `/send` is taken only from a page opened at the same name." In the browser tools' section (`:212`), after "no other web site can use the share through the browser", add "; their pages open at `localhost` too". |
| `docs/capabilities/tools/plugins-web-page/description.md` | yes | "open http://127.0.0.1:8770" becomes "open http://127.0.0.1:8770 (or http://localhost:8770)", and "Only this computer can open the page" gains ", at either name". The capability's yaml is unchanged. |
| `docs/release-notes/upcoming/<item folder>.md` [User-Visible] | yes | Under "Fixed": "LeafPeek's page opens at http://localhost:8770 as well as http://127.0.0.1:8770, and so do the pages of `leafpeek browser-check` and `leafpeek browser-share`. Any other name for this computer is still refused." |
| `README.md` [Public-API], [Public-CLI-API] | no | It names http://127.0.0.1:8770, which still works; no command or option changes, and `--share`'s default stays `127.0.0.1:8772`. |
| `README.md` [Public-Engine-API], `examples/` | no | No exported name changes. |
| `examples/web_page.py` [Public-Display-API] | no | It calls `web_page.serve`, unchanged. |
| `docs/plugins.md` [Public-Plugin-API] | no | Plugins' pages are framed by the app; their address does not change. |
| `docs/design.md` [Design-Decision] | no | Section 2 says everything listens only on 127.0.0.1, which stays true. |
| `CONTRIBUTING.md`, `AGENTS.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md` | no | Not touched. |
| `docs/compatibility.md` [Compatibility] | no | No system, picture source or reader limit changes. |

**Done when:** each row is done or checked.

## Step 4: final checks

- The changed test files on Windows; the full suite on Windows when the PC is free of the owner's two-computer test (or,
  if the orchestrator asks, left to the Mac at review, and said so in the round).
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: no errors (criterion 6).
- On Windows: `leafpeek run` from the worktree with `LEAFPEEK_DATA` on a scratch folder; headless Chrome and Edge (fresh
  profiles) open http://localhost:8770 and the page shows the app (its title in the DOM). Ctrl+Break stops it.

## Traceability

| Criterion | Step |
|---|---|
| 1 | 1, 2 |
| 2 | 1, 2 |
| 3 | 1, 2 |
| 4 | 1, 2 |
| 5 | 3 |
| 6 | 4 |
| 7 | the reviewer, on the Mac |

## Verification the tests cannot do

- **Safari** (criterion 7), on the Mac: http://localhost:8770 with `leafpeek run`, and a plugin's button clicked.
- **Firefox** is not installed on the Windows PC; not required.

## For the orchestrator

- **Skipped here, as agreed:** `tcw work advance` and `tcw work comment`. No blocker to record.
- **The two-computer test** uses `127.0.0.1` on both ends of the tunnel; this change does not affect it.
