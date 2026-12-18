---
verdict: rejected
judges: 1
decided-by: "orchestrator, multi-review (own reading, Codex read-only, bllm), 2026-12-16"
---
# Review round 1

The engine part holds: `_explain` runs before `_reading_after` on every path (`loop.py:186`, `:192`), so a first brief failure
keeps the earlier status; `PictureRate` counts pictures in (time − 5, time] and never reads an empty deque. Full suite 4283
passed; check-rules and validate clean.

## Findings to fix

1. **`/send` accepts a cut-off body** (`web_page.py`, `_message`). A `Content-Length` above 10,000 is read only to 10,000 bytes
   and parsed; a valid command padded with spaces past the limit is carried out (204). Refuse a length above 10,000 without
   reading anything, with the same 400 and sentence, and test it. (The cut-off is older than this change, but this change is the
   one that makes `/send`'s refusals exact.)
2. **The view offers `font_set` choices that `/send` does not enforce** (`host.py:244-245` against `_check_setting`, `:284`).
   `{"type":"setting","owner":"core","name":"font_set","value":"bogus"}` passes. `_check_setting` refuses a `font_set` value
   outside the same `CHOICES` the declaration lists, naming them, and a test sends one.

## Rejected

- bllm: "the first brief failure gives no_picture because `_failing` is None". Wrong: `_explain` sets `_failing` before
  `_reading_after` reads it; Codex confirmed the order, and criteria 20 and 21's tests cover it.
- Codex: a `Content-Length` larger than the bytes sent makes the read wait. True, and older than this change; it needs a time
  limit on every request of the page's server, so it is filed as its own item.
