---
verdict: accepted
judges: 1
---

# Review round 1

An adversarial code review of the branch (commits 49f39ff, 28bea87, 37e6ee6) against the spec and plan. Verdict: merge,
with notes; nothing blocks.

- **Interface and Decision 3:** every function and constant matches the spec; numbers are returned as written, nothing
  scales or rounds; `tone("bad", 2)` gives `#C56F61` with canopy text, from the source tree and from an unpacked wheel.
- **Drift:** a stale look.css, mark.svg or docs/look.md table fails; a generator writing wrong units failed seven tests in
  a scratch copy.
- **Packaging:** the wheel holds look.json, look.css and mark.svg, read through `importlib.resources`.
- **Elsewhere:** nothing outside `leafpeek/look/` reads it yet (a test says so); tests write only to `tmp_path`.
- **Notes, filed as the child item
  2026-12-15-the-shared-look-s-checks-hand-written-docs-table-rows-malformed-look-json-reported-by-key-unique-css-names:**
  docs tables compared only with the generator; some malformed look.json files not reported by key; mark colours checked
  without places; the build run from an installed copy rewrites its own files.
- After the merge into main (f6e1ee7): full suite 3553 passed, 46 skipped; `check-rules` exit 0; `tcw validate` 0 errors.
