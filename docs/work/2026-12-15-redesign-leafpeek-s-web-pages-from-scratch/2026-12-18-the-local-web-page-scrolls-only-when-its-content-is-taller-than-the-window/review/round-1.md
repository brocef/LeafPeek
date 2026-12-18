---
verdict: accepted
judges: 1
---

# Review round 1

The orchestrator, who did not build it, read the whole difference of implement round 1 (`bb19aa84`).

- The change is one rule, `body { margin: 0; }`, in the local app's own stylesheet. The library and the security policy are unchanged.
- **Measured by the builder in a real browser, with the app showing:** 16 px too tall before in each window taller than the content,
  and exactly the window's size after. Pages taller than the window still scroll to their end.
- The new test reads the built files, so it guards the rule and not the layout. The measurement is what shows the layout.
- **On main after the merge:** 110 passed in the test files that touch the web app and the release notes; check-rules exit 0; tcw validate
  clean. `npm test` passed on the same commit (410 tests). The whole Python suite was not run: no Python code under leafpeek/ changed.

## Filed separately

- Settings scrolls sideways in a narrow window: another cause, and older than this change.

## Open

- The owner's QA: reload the page; it should not scroll when everything fits.

## Decision

Accepted.
