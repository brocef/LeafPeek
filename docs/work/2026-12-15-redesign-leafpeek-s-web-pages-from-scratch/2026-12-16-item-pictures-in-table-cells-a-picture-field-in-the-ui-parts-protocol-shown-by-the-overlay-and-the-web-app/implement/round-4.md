# Implement round 4: the five findings of review round 1

**This round answers `review/round-1.md`** and does nothing else. Steps 8 to 10, the overlay, are not begun.

- Branch `item-icons`, worktree `.claude/worktrees/item-icons`.

## The findings

1. **One slow answer can stop every download: accepted.** Seen with a slow head, endless headers, a slow proxy, a slow picture, endless headers after it,
   a slow certificate exchange and a hanging name look-up. Now a download ends within 10 seconds.
2. **A proxy's text reaches the log: accepted.** The log names the kind of error. Only for a certificate that is not accepted does it give a reason, which is
   OpenSSL's own.
3. **Icons left unasked: accepted.** The page asks again after a minute for what is still missing, and never sooner.
4. **The guard's gaps: accepted.** Programs that tests start cannot download over http either. They can still ask a server on this computer. What the guard
   does not refuse is in its docstring.
5. **A half-written file after a crash: accepted.** One older than an hour is removed when LeafPeek first reads the folder. A newer one may be another
   LeafPeek's.

## How a download's limit is kept

**Not with a timer, as the review proposed.** Before every wait for the other side, the connection's own time limit is set to what is left of the 10 seconds
(`_opener` in `leafpeek/host/item_icons.py`). The thread that uses the connection closes it.

- So there is no timer that could be left over or could shut a later download's connection, and no lock is held while a connection is closed.
- It does not depend on whether shutting a connection wakes a thread that reads from it, which I could not check on Windows.

| What is slow | A timer that shuts the connection | What is built |
|---|---|---|
| connecting, a proxy, the certificate exchange, the head, headers, the picture, what follows it | would end it, once there is a connection to shut | ends it |
| looking up the site's name | cannot: there is no connection | cannot end it either; the download counts as failed at 10 seconds and the others go on |

**What can outlast the limit:** a look-up of the name that the system does not end. Its thread is left alone and makes no connection afterwards. If the system
never answered at all, about 7 such threads would be left in the first hour and one in each later hour. They do not keep LeafPeek from ending.

After `close`, a download still going on ends at the next thing that arrives, or after 5 seconds of silence.

## Departures

- **One timer for the page.** The task said that the views that come anyway can ask again. They do, but the page is not drawn again while the view's text stays the
  same, so a still table would never have asked. One timer for the whole page covers that; there is none for each ID.
- **`_create_connection`,** an attribute that Python's `http.client` keeps for its own tests, is replaced to make connections with the limit. It is the same in Python
  3.13 and 3.14 (read). If a later Python drops it, a test fails, and a download still counts as failed at 10 seconds.

## Tests, run just now

- `npm test`: **508 and 6 passed,** with the type checks and the import check.
- 27 Python test files (item icons, host, host process, web page, built app, guards, UI parts, and every other that uses the network), `-n 2`: **2674 passed, 3
  skipped.** Their timing tests in one process: **97 passed, 2 skipped.** After them one line was added (the protocol offered in the certificate exchange, as
  before this round), and the 139 tests of fetching passed again.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors, 0 warnings. The full suite was not run.
- **Each fix's tests were seen failing without it.** Then 13 rules of the new Python code were broken one at a time. Some were not noticed at first; the tests were
  made exact, and now each is.
- **In real time, by hand:** a partner sending one byte every 0.1 seconds, with the limit set to 2 seconds, was given up after 2.0 seconds in the certificate exchange,
  in the picture, inside one encrypted message and in the head.

## Not checked

- **Windows:** by reading only.
- **A real certificate and the real site** with the new code. The tests use https without certificates, and one test looks that certificates are asked for and
  checked. One icon downloaded by hand before the merge would settle it.

## Records

The spec (the time limit, asking again, keeping, the log, criteria 8, 11, 12, 14 and 15, a risk), `docs/displays.md`, `docs/design.md` and `CONTRIBUTING.md` are
changed. The capabilities, the README and the release note needed nothing.
