# Implement round 1

Built on Windows, branch `auto-letters` from main 672d2ad4, following the plan and the four build instructions of plan
review round 1 (comment 20261218T150612Z). The owner was playing on this PC, so only the affected test files were run, one
run at a time. The full suite was not run.

## What was built

- **D1.** `browser_share.system_of(browser)` takes the text after the last `" on "`. Text beginning `Win` gives
  `"windows"`, text beginning `Mac` gives `"mac"`, and anything else gives None, as do a missing field and one that is not
  text.
- **D2 and build instruction 3.** `SharedInput.pictures_from` is a property, None until the first picture.
  - `_follow` keeps the `about` that `latest()` returns.
  - It decodes the PNG first (`decode_png`). A picture that cannot be read is skipped before anything changes, so it
    leaves no system behind and tells nothing.
  - For a picture that can be read, it sets `_from` and then submits the pixels, so the picture is read with its own
    system's letters.
  - `PushInput.submit` is given the decoded array. Decoding first makes a picture's time later by the decoding time and
    copies the pixels once more, both small next to one picture a second (accepted in code review).
- **D4.** After a picture is handed on, `SharedInput` tells "The shared pictures come from a browser on Windows (Google
  Chrome 159 on Win32)." at the first picture and at each change of system. "on a Mac" and "on a system LeafPeek does not
  know" are the other forms, and "(not told)" is used when the page gave no browser.
  - A line counts as told only when `_say` had a `tell` to call.
  - The text is in a variable of its own, so the reason line's `told` in `_follow` is untouched.
- **D3 and D5.** `choose_set` and the share page are unchanged.

## Tests (`tests/test_browser_share.py`)

The new tests were seen to fail before the change, on the missing `system_of`, `pictures_from` None, and `('crossover',
None)`.

- **Criterion 1.** `system_of` over 10 cases:
  - Win32 and MacIntel;
  - Linux, iPhone, empty, None and a number;
  - two cut texts;
  - a user agent with an `" on "` of its own.
- **Criteria 2 and 5.** Five pictures through a real `Share` (Win32, Win32, MacIntel, MacIntel, none):
  - `pictures_from` is right as each one reaches `next()`;
  - exactly three lines are told.
- **Build instruction 3.** Win32, then a broken PNG said to come from a Mac, then Win32 again: one told line, and
  `windows` throughout and at the end.
- **Criterion 3 and build instruction 2.** An EXP message drawn with the Windows letters on a doubled 1366 × 768 game
  picture, read through `Engine.process` from a `SharedInput`:
  - with `auto`, it is read with `windows`, gives ("exp", 18), and the kept picture records `pictures_from: windows`;
  - with `crossover`, it is read with `crossover` and gives no line, so the line really needs the Windows letters.
- **Criterion 4.** `browser_app.host_for` with its settings as they start (`auto`) reads the same picture's line through
  the running host.

Runs on Windows:
- `tests/test_browser_share.py`: 114 passed.
- `tests/test_font_sets.py` with `tests/test_glyphs.py`: 35 passed.
- `leafpeek check-rules leafpeek/`: clean.
- `tcw validate`: clean.

## Measured (criterion 7)

- `system_of` over the 240 kept pictures' `pictures.json` gives `windows` for all 240. `choose_set("auto", …)` therefore
  gives `windows` for all 240.
- Read with `windows` with main's code, that is 66 gain lines and the job in all 240, against 0 and 0 with `crossover`, as
  the spec measured.
- With the gain messages item's reader it is 642 EXP and meso lines and 45 items.

## Documents

- `docs/compatibility.md`: the Chrome on Windows row now says it is read with Windows letters with `auto`, and links this
  item. Its mark stays Untested until the owner's QA.
- `docs/design.md`: section 5.5 now says what a browser's sharing tells, and section 9 now says which shared pictures are
  read with `crossover`.
- The gap of `tools/browser-share` is updated.
- A release note goes under "Changed".
- The QA plan is posted as comment 20261218T150943Z. The told line is the orchestrator's to check, and the crossover step
  is optional.

## Changed after code review of 1fbc9237

- The broken-picture test no longer sleeps. It wraps `decode_png` and waits until the reader has tried the broken picture.
  With the system set before decoding instead, it fails (`'mac' == 'windows'`). `tests/test_browser_share.py`: 114
  passed.
- `system_of` now sits below all the constants.

## Still to do

- Bring main in once gain messages is merged (build instruction 1). Both items change the same compatibility row area and
  design.md.
- The full suite, once the owner stops playing.
