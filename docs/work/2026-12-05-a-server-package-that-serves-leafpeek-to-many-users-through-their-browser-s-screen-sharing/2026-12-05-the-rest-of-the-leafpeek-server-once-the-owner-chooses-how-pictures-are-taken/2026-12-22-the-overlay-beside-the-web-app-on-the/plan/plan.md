# Plan: the overlay beside the live site

For the spec of 2026-12-23, corrected with it after the review. Criteria are the spec's. "WS" is the Windows session. The tests pass after each step, and each step can be merged by itself: until step 5 no player sees anything of it.

## Order

| | What | Why there |
|---|---|---|
| 1 | Step 0 here, in one sitting with step 0 of `2026-12-15-the-game-s`, **when the owner says so:** it covers that computer's whole screen for some 30 minutes | Both can change a design. The game's place is built before it all the same, since it draws nothing where the numbers do not fit |
| 2 | The whole item `2026-12-15-the-game-s` | Without it a drawing can lie in the wrong place |
| 3 | The branches `site-parts` **and** `use-it-here` are merged, before step 5 | Both change `sharing.ts` and `ShareStrip.tsx`, and the second one moves a share from tab to tab, on which the spec's section 5 builds |
| 4 | Steps 1 to 7 here | |

Steps 1 and 3 share only the examples file, so two agents can build them side by side. Step 2 follows 1, step 4 follows both, step 5 follows 3.

## Steps

| | Step | Files | Proved by |
|---|---|---|---|
| 0 | **Try the riskiest thing** *(WS; nothing is merged)* | scripts in the scratch folder; the numbers go into `implement/round-1.md` | the list below |
| 1a | **The package** *(a commit of its own; the owner agreed on 2026-12-23)* | `pyproject.toml`: `websockets==17.4` in the extras `mac` and `windows` | it installs on both systems |
| 1b | **The overlay's end of the connection** | new `leafpeek/host/page_link.py`, `tests/test_page_link.py`, `tests/overlay_link/examples.json` | 1, 2, 4, 5, 10, 16, 23 |
| 2 | **`leafpeek overlay --page`** | `leafpeek/tools/overlay.py`, `leafpeek/host/targets.py`; new `tests/test_overlay_page.py` | 8, 9, 11, 12, 17, 19, 21 |
| 3 | **The page's end, in the library** | new `web/library/src/overlay/` (`index.ts`, `link.ts`, `proof.ts`, `less.ts`, and *added while building* `code.ts`, `permission.ts`), `web/library/package.json` (the export `./overlay`), `web/library/scripts/import-check.mjs`; new `web/library/test/overlay/` | 3, 4, 7, 8, 10, 16, 23 |
| 4 | **Both ends in a real browser** | new `tests/test_overlay_page_in_browser.py`, `tests/overlay_link/page.html` | 6 |
| 5 | **The site** | below | 13, 14, 15, 18, 19, 20, 22 |
| 6 | **On Windows** *(WS)* | mends only; the tests of 1, 2 and 4 run there, and step 0's measuring once more with the real thing | all but 13 to 15, 18, 20 and 22 |
| 7 | **Documents and records** | below | `tcw validate` |
| 8 | **Online, then the owner's test** | the site's command, after the owner's yes; the package file at the next release | `spec/qa-plan.md` |

**Files of step 5,** in `official-web-app/`: `shared/policy.ts`, `next.config.mjs`; new `app/(player)/overlay.ts` (the state), `overlay-key.ts` (what is kept), `overlay-words.ts`, `OverlayPage.tsx`; `sharing.ts` (one function, `lastLook`), `pages.ts`, `Shell.tsx`,
`ShareStrip.tsx`, `delete-part.ts`; `app/privacy/Notice.tsx`, `DataHere.tsx`; `test/plain/overlay.test.ts` (new), `pages.test.ts`, `policy.test.ts`, `kept.test.ts`; `test/browser/overlay.test.ts` (new), `delete.test.ts`,
`chromium.ts`.

## What each step needs to know

**Step 0, on the Windows PC, without the game. It covers the whole screen of that computer for some 30 minutes, so it waits until the owner says when.** A Chrome with a profile folder of its own, never the owner's.

- **The page comes over `https`, with the site's own headers,** so that we are the first to try `https` to `ws://127.0.0.1`, and not the owner. The headers are those of `official-web-app/next.config.mjs`, and the policy that of
  `shared/policy.ts`, each with this item's change. The page's script has the answer's `nonce`, and its worker the policy of `shared/reader-files.ts`.
- **The server** is Python's `ThreadingHTTPServer` on `127.0.0.1:8443`, its socket wrapped by an `ssl.SSLContext`.
- **The certificate is trusted by that Chrome alone.** `openssl`, which Git for Windows brings, makes one for `leafpeek.test` that lasts 2 days (`openssl req -x509 -newkey rsa:2048 -nodes -days 2`, with
  `subjectAltName=DNS:leafpeek.test`). It goes into no store of Windows. Chrome is given the SHA-256 checksum of its public key, in base64, with `--ignore-certificate-errors-spki-list=<checksum>`, which counts only beside
  `--user-data-dir`. The certificate and its key are deleted afterwards.
- **The name:** `--host-resolver-rules="MAP leafpeek.test 127.0.0.1"`, so nothing is asked of the internet. The page is `https://leafpeek.test:8443/`.
- **It counts as a public site:** `--ip-address-space-overrides=127.0.0.1:8443=public`.
- **Beside it:** a WebSocket server at `ws://127.0.0.1:8773`, and a stand-in window without a border over the whole screen, which is shared (`--auto-select-desktop-capture-source=<its title>`) and covers Chrome.
- **First of all:** does the connection come about? If the browser refuses it as mixed content or by the policy, the console's line says which. Then stop and tell the orchestrator.
- **The windows:** a window that lies partly outside the screen, and a screen scaling of 125 %, are measured in the same sitting by step 0 of "The game's place".
- **The question:** what Chrome and Edge show at the press, and what the page gets after yes, no, and closing the question. What `navigator.permissions.query({ name: "loopback-network" })` says each time.
- **The pace:** a worker of the page takes the shared pictures and posts about 24 KB twice a second to the page, which sends them on, for 15 minutes. The server writes down when each arrives.
- **Good is:** at most 1 second between a post and its arrival in 99 of 100, also after the first 5 minutes, and never more than 3.
- **If not:** the same with the connection in a worker of the page. If that is good, `link.ts` runs there, and the spec's section 5 is corrected before step 3. If neither is, stop and tell the orchestrator.

**Step 1b**

- `PageLink(address, keys, port=8773, clock=…, code=None)`. `port` is the one that it really listens at, also when a test gives 0. `address` is the page's; `keys` reads and writes `overlay-page.json`, by writing a new file and renaming it, with mode 600 where there are modes.
- It listens on a socket of its own, made as `QuietServer.server_bind` makes one (`served`, `platform.bind_alone`), and gives it to `websockets.sync.server.serve(sock=…, origins=[address], process_request=…, compression=None)`.
  `process_request` refuses a wrong `Host` and every path but `/`. `websockets` is imported inside the function, for criterion 17.
- **Limits:** 1 MB a message, 4 connections that have proved nothing, 5 seconds to prove it. The seconds count from the connection's beginning, for the whole joining. One thread cuts the socket when they are over, since the
  connection's own threads can hang *(added after the review)*.
- **The messages,** JSON as text. `n` and `m` are 32 random bytes in base64url.

  | From | Message |
  |---|---|
  | page | `{"type": "hello", "link": 1, "by": "code" or "key", "n": …}` |
  | overlay | `{"type": "hello", "link": 1, "m": …, "proof": …}` |
  | page | `{"type": "proof", "proof": …}` |
  | overlay | `{"type": "joined", "leafpeek": "<version>"}` |
  | page | `{"type": "view", "view": …}`, `{"type": "same"}`, `{"type": "nothing"}` (no game is shared) |
  | overlay | `{"type": "send", "message": …}` (a display's message), `{"type": "replaced"}` |

- **A proof** is `HMAC-SHA-256(secret, "leafpeek-overlay-1\n<overlay or page>\n<address>\n<port>\n<n>\n<m>")`. The lasting key is the same with the word `key`. They are compared with `hmac.compare_digest`.
- **Why the port is in it:** another program at the port that the page asks could else pass everything on to an overlay at another port (`--port`), and stand between the two.
- **Another number of the connection** *(added while building)*: the greetings and the proofs are the same for every number, `leafpeek-overlay-1` included. Both ends prove themselves first, so the page
  sends its proof also to an overlay with another number, and says its sentence then. After that proof the overlay shows its notice and ends the connection, without `joined`, a new key or a used code. Else any program could put a
  notice on the game.
- **Without a fitting secret** *(added while building)* the overlay greets all the same, with a proof made from random bytes. For the page that is one case: a wrong proof.
- The overlay saves the new key when the page's proof is right, and only then says `joined`. The page saves it when it hears that. If that word is lost, the player joins anew with `--join`.
- **Sending never holds up the drawing:** messages go through a queue of 100 and a thread of the connection's own. A full queue ends the connection.
- `examples.json` holds secrets, random bytes, the proofs and the key, written once with Python's `hmac` and read by both sides' tests.

**Step 2**

- `--page ADDRESS`, `--join`, and `--port` for tests. The address is cut to scheme, name and port. Without a key for it, or with `--join`, a code is made, printed in the address, and opened as the next point says.
- **The code never goes to `desktop.open` itself.** `leafpeek/desktop.py` logs an address that could not be opened and shows it as a notice (`_tell`, `_shown`). And the address would stand in the command line of `open` on a Mac and
  of the browser on Windows, which other programs can read.
- **Instead** the overlay writes `overlay-join.html` in the LeafPeek folder, with mode 600 where there are modes, made anew under a random name and renamed. It holds only a script that calls `location.replace` with the address, written
  by `json.dumps`, and `<meta name="referrer" content="no-referrer">`. `desktop.open(Target("web", <file>.as_uri()))` opens it. It is deleted after joining, after 10 minutes, at the end, and at a start that finds an old one.
- `Connected` today mixes where views come from with drawing them. The second part becomes a class that both kinds use; the first stays as it is, with its tests.
- While nothing is there to draw, it draws `bare(…)` of `placing.py` with the state's notice. It keeps the last view for that, for the list of plugins in the settings window.
- **When no view has ever come,** there is nothing to keep: `bare(None, window)` then gives an empty view (`plugins` empty, `scale` 1, the window's size as `picture`). That case is added to `bare` here.
- **The states** are those of the spec's section 4, and one value holds which: `code`, `waiting`, `nothing`, `views`, `gone`. Only in `views` does the clock count to 5 seconds. A connection that ends in `nothing` leaves it `nothing`.
- **The notice of `waiting`** names `--join`. A code that has become too old unused leads to it as well *(added while building)*.
- `PageTargets(Targets)` in `targets.py` has the two sentences. The site's name in a notice comes from the address.
- Another number of the connection has a notice of its own (spec, section 6).
- An address that is refused, and a taken port, are one line on standard error and exit code 1.

**Step 3**

- `new OverlayLink({ connection, by, secret, keep, reached, port, page, open })`: `open` makes the WebSocket, for tests. Only the port can be named and no address *(changed while building)*, so the page can reach no other computer. `keep` gets the lasting key. `look()` is called once for each **new** look at the shared window, and sends the view when it is another
  one than last, else `same`. `nothing()` says that nothing is shared; so it does when it joins and nothing is. `current()` and `subscribe()` as in `BrowserReader`.
- **After `nothing()` the next `look()` sends the whole view,** also when it is the same one as last. The overlay has dropped it, and `same` brings none back.
- **A view must fit** *(added after the review)*: `scale` from 0.25 to 16, each side of `picture` from 1 to 16,384 or `picture` null, at most 200 plugins. The overlay passes over any other. So `look()` counts such a view as not
  sent, and says no `same` for it, which would hold the view before it.
- **No timer of its own** for sending and trying again, which hangs on `look()` too: at most every 5 seconds. One timer gives up what has not joined after 5 seconds *(added while building)*: else a mute program
  at the port would leave the page at "connecting" for ever. They count from the beginning where the browser asks nobody, else from the player's Allow or the opened connection *(corrected in round 4)*.
- **The library knows the permission** *(moved here from step 5)*, since only it tells Block from X. A try that nobody pressed for is made only when the browser need not ask.
- **X and a closed program look the same** *(found while building)*: the browser asks only once something answers at the port, so both end with the code 1006 and "prompt". One sentence covers both.
- **`takeCodes`** takes the code out of the address *(moved here from step 5)*, at the start and at each change behind `#`.
- **It says whether the browser still gave "prompt" while the page was connected** (`current().reached`), for the permission in step 5 *(corrected in round 4)*. The site keeps it after each change, true or false.
- `proof.ts` uses `crypto.subtle`, which there is on `https` and on `localhost`.
- When the connection ends without a word, it sends `{"type": "text_size", "size": null}` to the page's own host (`docs/displays.md`, "The overlay for a host somewhere else").
- `less.ts` leaves out the fields that the spec names. **It leaves out and does not pick,** so that a key that a later overlay needs is not forgotten here.
- The library never names the app (`tests/test_official_web_app_apart.py`).

**Step 4** starts Chromium as `tests/test_reader_page_in_browser.py` does. `page.html` loads the library's built files and stands in for a page with a host. It runs without the question, since a page on `127.0.0.1` is not asked.

**Step 5**

- **`overlay.ts`** is a class without React, as `sharing.ts` is. It connects while `stage` is `reading`, this browser has a key, and the browser allows it; also when it joins, whatever the stage. At `ended` it sends `nothing`.
- **A new look, and nothing else, calls `look()`.** `sharing.subscribe` tells much more: every change of its state, and each second how long a hanging reader has been silent (`#listen`, from 20 seconds on). So `sharing.ts` gets
  `lastLook()`, the reader's `current().look`. That is another object after each look, and `overlay.ts` calls `look()` only when it is another one than last.
- **The permission** is asked for by the library since step 3 (`permission()`, and `why` of the link's state). The site can still listen to `change`, so that a blocked page notices by itself.
- **A connection that succeeded counts as allowed.** Chrome does not ask for a page at `http://localhost`, and its answer stays "ask" there. So when a connection has succeeded and the answer is still "ask", `"asks": false` is kept
  beside the key and given to the link as `reached: true`, and the page connects by itself from then on. `denied` counts more than that.
- **The code's address** is `<the page's address>/#/overlay/<code>`, the code being 32 bytes in base64url, 43 letters *(settled in step 1b)*.
- **The code** is taken by the library's `takeCodes`, called when the module is loaded: from `location.hash` then **and at each `hashchange`**, and the address becomes `#/overlay` with `history.replaceState`, before anything is drawn. Its listener is added when the module is
  loaded, so it is called before those of the pages. `pages.ts` knows `#/overlay` alone. A later code replaces one that was not used.
- **At the start that is too late** *(found while building)*: Next.js notes the address before the page's modules are loaded, and writes it back. So a script in the head of every page (`app/early.ts`) takes the code out first and hands it to that
  module. `takeCodes` stays for a code that comes into the open page.
- **The sign-in page takes the code out as well** *(added while building)*, drops it, and says to sign in and to open the address once more (spec, section 3).
- **A browser that cannot share** (`sharing.current().cannot` is `browser`) is not joined: no button, no connection, and the code is taken from the address and dropped. The overlay's code is not used up by that.
- **The line to start the overlay** is made by one function in `overlay-words.ts` from the site's address and whether this browser has a key: without one it ends in `--join`. The command that updates the overlay stands there too.
- **The key** lies at `leafpeek-overlay` in `localStorage`, in one entry with `asks`. The other tab hears of it by the event `storage`.
- **The policy** is one more word in `connect-src`. `version.ts` counts the headers, so open pages say that there is a new version.
- **The browser test** starts Chromium with the front's port as `public`. The browser is led from the overlay's port to a free one *(changed while building)*, so an overlay that runs on the same computer is not touched. The permission is set
  through the browser's debugging interface (`Browser.setPermission`), which also knows `denied` and `prompt`. The overlay there is a small server in the test (`test/overlay-program.ts`), and not Python; the examples of the proofs hold for it too.
- The words for the player are those of the spec, sections 3 to 5.

**Whenever the connection's number rises later,** the release comes first, and the site right after it. The number 1 needs no such order.

**Step 8:** the package file is made with `python -m build --wheel` (or `uv build --wheel`) from the release's tag. Before it is offered, the WS installs it on Windows with the two commands, in a folder of its own, and starts `leafpeek overlay --help`.

## Documentation Sync

| Document | What |
|---|---|
| `docs/design.md` [Design-Decision] | Section 2: the paragraph on the overlay joined to a server gives way to the overlay joined to a page on this computer. 12.5 (where the parts run) and 12.8. A line in the review history |
| `docs/displays.md` [Public-Display-API] | "The overlay for a host somewhere else": `--page`, the messages and the proofs, `@leafpeek/web/overlay` for a page of one's own, and when the number rises: never before a release has it |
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
