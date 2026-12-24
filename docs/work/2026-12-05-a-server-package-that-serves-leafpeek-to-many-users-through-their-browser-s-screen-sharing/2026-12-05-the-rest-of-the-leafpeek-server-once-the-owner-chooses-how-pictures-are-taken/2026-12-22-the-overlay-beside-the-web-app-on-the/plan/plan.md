# Plan: the overlay beside the live site

For the spec of 2026-12-23. Criteria are the spec's. "WS" is the Windows session. The tests pass after each step, and each step can be merged by itself: until step 5 no player sees anything of it.

## Order

| | What | Why there |
|---|---|---|
| 1 | Step 0 here, in one sitting with step 0 of `2026-12-15-the-game-s` | Both can change a design, and nothing is built yet |
| 2 | The whole item `2026-12-15-the-game-s` | Without it a drawing can lie in the wrong place |
| 3 | The branch `site-parts` is merged | It changes `sharing.ts` and `ShareStrip.tsx` |
| 4 | Steps 1 to 7 here | |

Steps 1 and 3 share only the examples file, so two agents can build them side by side. Step 2 follows 1, step 4 follows both, step 5 follows 3.

## Steps

| | Step | Files | Proved by |
|---|---|---|---|
| 0 | **Try the riskiest thing** *(WS; nothing is merged)* | scripts in the scratch folder; the numbers go into `implement/round-1.md` | the list below |
| 1a | **The package** *(a commit of its own, after the owner's yes)* | `pyproject.toml`: `websockets==17.4` in the extras `mac` and `windows` | it installs on both systems |
| 1b | **The overlay's end of the connection** | new `leafpeek/host/page_link.py`, `tests/test_page_link.py`, `tests/overlay_link/examples.json` | 1, 2, 4, 5, 10, 16 |
| 2 | **`leafpeek overlay --page`** | `leafpeek/tools/overlay.py`, `leafpeek/host/targets.py`; new `tests/test_overlay_page.py` | 8, 9, 11, 12, 17 |
| 3 | **The page's end, in the library** | new `web/library/src/overlay/` (`index.ts`, `link.ts`, `proof.ts`, `less.ts`), `web/library/package.json` (the export `./overlay`), `web/library/scripts/import-check.mjs`; new `web/library/test/overlay/` | 3, 4, 7, 8, 10, 16 |
| 4 | **Both ends in a real browser** | new `tests/test_overlay_page_in_browser.py`, `tests/overlay_link/page.html` | 6 |
| 5 | **The site** | below | 13, 14, 15 |
| 6 | **On Windows** *(WS)* | mends only; the tests of 1, 2 and 4 run there, and step 0's measuring once more with the real thing | all but 13 to 15 |
| 7 | **Documents and records** | below | `tcw validate` |
| 8 | **Online, then the owner's test** | the site's command, after the owner's yes; the package file at the next release | `spec/qa-plan.md` |

**Files of step 5,** in `official-web-app/`: `shared/policy.ts`, `next.config.mjs`; new `app/(player)/overlay.ts` (the state), `overlay-key.ts` (what is kept), `overlay-words.ts`, `OverlayPage.tsx`; `pages.ts`, `Shell.tsx`,
`ShareStrip.tsx`, `delete-part.ts`; `app/privacy/Notice.tsx`, `DataHere.tsx`; `test/plain/overlay.test.ts` (new), `pages.test.ts`, `policy.test.ts`, `kept.test.ts`; `test/browser/overlay.test.ts` (new), `delete.test.ts`,
`chromium.ts`.

## What each step needs to know

**Step 0, on the Windows PC, without the game.** A Chrome with a profile folder of its own, never the owner's.

- **The set-up:** a small page on `127.0.0.1`, and Chrome started with `--ip-address-space-overrides=127.0.0.1:<port>=public`, so that the page counts as a public site. A WebSocket server at another port. A stand-in window without a
  border over the whole screen, which is shared (`--auto-select-desktop-capture-source=<its title>`) and covers Chrome.
- **The question:** what Chrome and Edge show at the press, and what the page gets after yes, no, and closing the question. What `navigator.permissions.query({ name: "loopback-network" })` says each time.
- **The pace:** a worker of the page takes the shared pictures and posts about 24 KB twice a second to the page, which sends them on, for 15 minutes. The server writes down when each arrives.
- **Good is:** at most 1 second between a post and its arrival in 99 of 100, also after the first 5 minutes, and never more than 3.
- **If not:** the same with the connection in a worker of the page. If that is good, `link.ts` runs there, and the spec's section 5 is corrected before step 3. If neither is, stop and tell the orchestrator.

**Step 1b**

- `PageLink(address, keys, port=8773, clock=…, code=None)`. `address` is the page's; `keys` reads and writes `overlay-page.json`, by writing a new file and renaming it, with mode 600 where there are modes.
- It listens on a socket of its own, made as `QuietServer.server_bind` makes one (`served`, `platform.bind_alone`), and gives it to `websockets.sync.server.serve(sock=…, origins=[address], process_request=…, compression=None)`.
  `process_request` refuses a wrong `Host` and every path but `/`. `websockets` is imported inside the function, for criterion 17.
- **Limits:** 1 MB a message, 4 connections that have proved nothing, 5 seconds to prove it.
- **The messages,** JSON as text. `n` and `m` are 32 random bytes in base64url.

  | From | Message |
  |---|---|
  | page | `{"type": "hello", "link": 1, "by": "code" or "key", "n": …}` |
  | overlay | `{"type": "hello", "link": 1, "m": …, "proof": …}` |
  | page | `{"type": "proof", "proof": …}` |
  | overlay | `{"type": "joined", "leafpeek": "<version>"}` |
  | page | `{"type": "view", "view": …}`, `{"type": "same"}`, `{"type": "nothing"}` (no game is shared) |
  | overlay | `{"type": "send", "message": …}` (a display's message), `{"type": "replaced"}` |

- **A proof** is `HMAC-SHA-256(secret, "leafpeek-overlay-1\n<overlay or page>\n<address>\n<n>\n<m>")`. The lasting key is the same with the word `key`. They are compared with `hmac.compare_digest`.
- The overlay saves the new key when the page's proof is right, and only then says `joined`. The page saves it when it hears that. If that word is lost, the player joins anew with `--join`.
- **Sending never holds up the drawing:** messages go through a queue of 100 and a thread of the connection's own. A full queue ends the connection.
- `examples.json` holds secrets, random bytes, the proofs and the key, written once with Python's `hmac` and read by both sides' tests.

**Step 2**

- `--page ADDRESS`, `--join`, and `--port` for tests. The address is cut to scheme, name and port. Without a key for it, or with `--join`, a code is made, printed in the address, and opened with `desktop.open(Target("web", …))`.
- `Connected` today mixes where views come from with drawing them. The second part becomes a class that both kinds use; the first stays as it is, with its tests.
- While nothing is there to draw, it draws `bare(…)` of `placing.py` with the state's notice. It keeps the last view for that, for the list of plugins in the settings window.
- `PageTargets(Targets)` in `targets.py` has the two sentences. The site's name in a notice comes from the address.
- An address that is refused, and a taken port, are one line on standard error and exit code 1.

**Step 3**

- `new OverlayLink({ address: "ws://127.0.0.1:8773/", page: location.origin, secret, by, connection, open })`: `open` makes the WebSocket, for tests. `look()` is called after each look at the shared window, and sends the view when it is another
  one than last, else `same`. `current()` and `subscribe()` as in `BrowserReader`.
- **No timer of its own.** Trying again hangs on `look()` too: at most every 5 seconds.
- `proof.ts` uses `crypto.subtle`, which there is on `https` and on `localhost`.
- When the connection ends without a word, it sends `{"type": "text_size", "size": null}` to the page's own host (`docs/displays.md`, "The overlay for a host somewhere else").
- `less.ts` leaves out the fields that the spec names. **It leaves out and does not pick,** so that a key that a later overlay needs is not forgotten here.
- The library never names the app (`tests/test_official_web_app_apart.py`).

**Step 4** starts Chromium as `tests/test_reader_page_in_browser.py` does. `page.html` loads the library's built files and stands in for a page with a host. It runs without the question, since a page on `127.0.0.1` is not asked.

**Step 5**

- **`overlay.ts`** is a class without React, as `sharing.ts` is. It listens to `sharing`: `subscribe` fires after each look. It connects while `stage` is `reading`, this browser has a key, and the permission is `granted`; also when it joins, whatever
  the stage. At `ended` it sends `nothing`.
- **The permission:** `permissions.query({ name: "loopback-network" })` in a `try`; an unknown name counts as "ask". Never `local-network-access`, which crashes older Chromes [1 of the spec's list]. It listens to `change`.
- **The code** is taken from `location.hash` when the module is loaded, and the address becomes `#/overlay` with `history.replaceState`, before anything is drawn. `pages.ts` knows `#/overlay` alone.
- **The key** lies at `leafpeek-overlay` in `localStorage`. The other tab hears of it by the event `storage`.
- **The policy** is one more word in `connect-src`. `version.ts` counts the headers, so open pages say that there is a new version.
- **The browser test** starts Chromium with the front's port as `public`, and `MAP * ~NOTFOUND` gets `EXCLUDE 127.0.0.1` beside it. The permission is given with Playwright's `grantPermissions`; its list in 1.66.1 names
  `local-network-access`, which Chrome takes for both. The overlay there is a small server in the test, with the examples' secret, and not Python.
- The words for the player are those of the spec, sections 3 to 5.

**Step 8:** the package file is made with `python -m build --wheel` (or `uv build --wheel`) from the release's tag. Before it is offered, the WS installs it on Windows with the two commands, in a folder of its own, and starts `leafpeek overlay --help`.

## Documentation Sync

| Document | What |
|---|---|
| `docs/design.md` [Design-Decision] | Section 2: the paragraph on the overlay joined to a server gives way to the overlay joined to a page on this computer. 12.5 (where the parts run) and 12.8. A line in the review history |
| `docs/displays.md` [Public-Display-API] | "The overlay for a host somewhere else": `--page`, the messages and the proofs, `@leafpeek/web/overlay` for a page of one's own, and when the number rises |
| `README.md` [Public-CLI-API], [Public-API] | `leafpeek overlay --page` under "Commands"; how to play with the site and the overlay; with the release, the two commands |
| `docs/compatibility.md` [Compatibility] | "A browser's screen sharing": "Overlay on the game" becomes Untested for Chrome and Edge on Windows with the site, and Supported after the owner's test. The gap in `tools/browser-share` about the overlay stays true |
| `official-web-app/docs/design.md`, its `README.md` | The page `#/overlay`, the policy, the key, and what the page takes from the overlay |
| `AGENTS.md` [Agent-Rules] | One line: `leafpeek/host/page_link.py` is reviewed by a person, as design section 2 says |
| `docs/release-notes/upcoming/2026-12-22-the-overlay-beside-the-web-app-on-the.md` [User-Visible] | For players, and under "For plugin authors" nothing |
| Records | those of `capabilities.yaml` |

`examples/web_page.py`, `docs/plugins.md` and the other entries do not fire.

**For the orchestrator:** `2026-12-15-the-overlay` (part C) can be discarded once this is merged. Child 25 brings "Capture" and "Report".

## Verification

- Near tests in each step. The whole suite of the library, on the Mac and on Windows, and the site's `npm test` and `npm run test:full` once before the merge of step 5.
- `leafpeek check-rules leafpeek/` ends with 0.
- **No test can show** the browser's question on the real site, the pace over an evening, and the drawings on the real game. Those are the owner's (`spec/qa-plan.md`, 1, 2 and 4).
