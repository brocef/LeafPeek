---
verdict: accepted
judges: 1
---
# QA round 1: `leafpeek host-process`

## Scenarios

- **Passed:** the automated test drives the real command end to end: pictures in, views out, a click, a page,
  refusals, ending on closed input, on SIGTERM, and with nobody reading.
- **Passed:** by hand, with a recorded 2560 × 1440 picture: 5 views, scale 2, the Debugger showing level 43, EXP,
  HP, MP, name and job; exit 0.
- **Passed:** `leafpeek run` is unchanged (no file it uses changed except `inputs.py`, whose PNG decoding moved into
  `decode_png` with the same checks; its tests pass).
- **Not run:** use from another language; the LeafPeek server is held.
