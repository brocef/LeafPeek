# The browser check's and the share's pages on the shared look

Child 4 of the web app (part 1 of the web redesign). The parent's spec is the contract: `../spec/spec.md`, section "The
browser check's and the share's pages"; the parent's plan, "Step 4", says what this child delivers and which files it
touches.

## What and why

`leafpeek/tools/browser_check.html` and `browser_share.html` have hand-written colours. They link `/look.css` and use its
variables; their layout and words do not change. `browser_check.py` and `browser_share.py` each serve `/look.css` through
`leafpeek.look.text`, behind the `Host` check they already have.

## Acceptance

The parent spec's criterion 7, criterion 17 for the two HTML files, and 34 for what this child adds.

## Blockers

None. It touches no file its siblings touch, apart from `tests/test_look.py`'s `READERS` (a one-line change), so it can be
built beside any of them.
