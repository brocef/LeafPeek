---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026, after the merge. A separate reviewer that did not write the code read dc51836c, whose files have not changed since. It found no defect. The orchestrating session wrote this round.

## Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, the button's place | Met | `test_open_web_ui_stands_on_a_line_that_was_free_and_moves_nothing`, at scale 1 and 2 |
| 2, no button without an address | Met | `test_open_web_ui_opens_the_page_once_and_is_not_there_without_an_address`; `leafpeek overlay` has no address |
| 3, exactly the page's address, once | Met | The same test. The address comes from the function that also gives the printed line |
| 4, `--port N` | Met | `test_the_overlay_s_open_web_ui_opens_the_page_this_run_serves`; the port is the one the server really holds, so `--port 0` is right too |

- **Tests:** seven fail without the change. The test files pass.
- **The page is always there** when the button is: it is served before the overlay starts.
- **A browser that does not start** gives its reason in the settings window, as "Report issue" does.

## Not checked

- A click in a real browser: in the QA plan.
- Whether a browser that starts slowly holds up the overlay on Windows for a moment. "Report issue" opens it in the same way.

**Capability** `tools/settings-window`: it names the button, and says where there is none, as the code does.
