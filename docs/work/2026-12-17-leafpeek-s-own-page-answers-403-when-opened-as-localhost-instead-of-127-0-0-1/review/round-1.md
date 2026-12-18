---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed on the Mac by a read-only `adversarial-code-reviewer` that did not write the code: branch `localhost` at `78e748c2`.
It ended DONE: nothing blocks the change. Rejected only so four small fixes land before the merge.

## What holds

- Every GET and POST of the three servers goes through `own_host` or `own_post` (`web_page.py:80, 127`; `browser_check.py:146,
  157`; `browser_share.py:66, 92`); no POST checks the Host alone; no other method is handled (501).
- No other website gains a way in: any other name fails `own_host`, a rebinding pair fails because `own_post` calls it, a page
  on another port of localhost has the wrong Origin, `Origin: null` and a missing Origin are refused, and no answer carries
  CORS headers.
- Only the name's case is ignored. Refused: a doubled port, an empty port, `localhost: 8770`, a trailing space or tab,
  `08770`, `+8770`, `127.0.0.01`, `0x7f000001`, `[::1]`, an empty Host; and Origins with a trailing space or `/`, a user name,
  `https`, `HTTP://`.
- The share's `X-LeafPeek` check, `latest` and `SharedInput` are unchanged; `WAIT` is lowered through `monkeypatch`.
- The tests fail without the fix, send no body on a refused POST, sleep nowhere, and leave no thread. No co-author lines.

## Checks

Full suite on the Mac at `78e748c2`: 4,429 passed, 112 skipped. `check-rules`: exit 0. `tcw validate`: 0 errors.

## Findings, for implement round 2

1. Removing `origin.startswith("http://")` from `own_post` passes every test: add an Origin with no scheme to the refused ones.
2. `localhost:8770:8770` is refused but untested: add it to `REFUSED`.
3. `docs/displays.md:216` reads as if `--share localhost` works: name the three tools' pages, and say readers keep `127.0.0.1`.
4. `docs/displays.md:159`: drop "always" (a program on `[::1]` can take `localhost`).
