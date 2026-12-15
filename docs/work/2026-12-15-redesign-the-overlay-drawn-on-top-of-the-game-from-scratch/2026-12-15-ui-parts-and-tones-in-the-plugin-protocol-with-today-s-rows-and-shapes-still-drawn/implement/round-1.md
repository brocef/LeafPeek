# Implement, round 1

Branch `worktree-agent-ac36b8bab685df6a4`, after main's shared look (f6e1ee7). Commits: c21ef3d (step 1), 0ccfa95 (step 2),
875a2a2 (step 3, the host and the view's readers), cd80ba5 (steps 3 and 4, the tests and the example plugins), fd39b92
(step 5, documents and records), 00ea495 (three tests the full suite found out of date).

## What was done, step by step

1. **The kit** (`leafpeek/ui_parts.py`, exported by `leafpeek.plugin`): every part, value (`Cell`), tone, `Outline`,
   `Label`, `Line` with a tone, `Row` both ways, actions for buttons, table rows, chips, inputs and paged tables, and
   `Plugin.leafpeek_version` from `hello`. Each class checks itself with the host's own check, so the two cannot differ.
   After `input` and `page` the kit draws again, as after a click. Tests: `tests/test_ui_parts_kit.py`.
2. **The displays' reader and the formats** (`leafpeek/host/ui_parts.py`: `read`, `number_text`, the price, range, age
   and clock forms), with `tests/ui_parts/display.json` and `formats.json` and `tests/test_ui_parts_display.py`,
   including 1,000 random values (fixed seed) and whole numbers up to `10**400`. The random test found a real overflow
   (`math.isfinite(10**400)`), fixed where every number check goes through.
3. **The host.** First the measurement (below). Then `Drawing.of` checks and converts every drawing, refusing by place
   with LeafPeek's own field names; the reason goes in the plugin's problem with LeafPeek's version, and once in the
   core's log on each change to refused; a line too long or not JSON is refused the same way. `hello` gains `leafpeek`.
   `Host.send` takes `input` and `page` with the spec's checks (a lone surrogate also refused for `click`). The overlay
   (`screen.py`), `panel.html` (colours from `/look.css`, no hex left), the local page (serves `/look.css`) and the `G`
   message (puts `look.css` inside `panel.html`) read the new view. The tests the spec names were rewritten.
   Tests: `tests/ui_parts/valid.json` (13 cases) and `refused.json` (74 cases, one marker each, absent from every error),
   `tests/test_ui_parts_host.py`, and additions to `tests/test_host.py` (criterion 7) and `tests/test_host_process.py`
   (criterion 8's `G` answer). Each new behaviour test was seen red by breaking the code it names.
4. **The example**: `tests/plugins/parts_example/` (the Kill Counter in parts) and `tests/plugins/kill_counter_rows/`
   (the old one, verbatim from the previous `docs/plugins.md`), both run by a host; an input, a page and a click reach the
   parts one, and the old one's Reset still clears.
5. **Documents**: `docs/plugins.md` ("Writing one" both ways, a new "UI parts" section with the measured limits and
   letters as code points, "In another language" with `hello`'s `leafpeek`, `input`, `page` and refusals),
   `docs/displays.md`, `docs/design.md` 12.5 and 12.8, the parent's `spec/foundation.md` section 6, the release note,
   the taxonomy's `ui-part` and `tone`, and the four capabilities' descriptions. A test keeps the docs' two Kill Counters
   equal to the files the tests run and checks the JSON example is accepted. `README.md`'s entries did not fire;
   `examples/web_page.py` still runs (`tests/test_host.py`).

## The measurement

Worst case (final check answers): letters outside the basic range, ids at 500 letters counted as letters, numbers at
their bounds, labels with every field; Apple M5 Max. At the proposed limits the message was 2,046,770 bytes and the view
2,046,840, checked in about 30 ms: over 1 MB. Chosen: 2,000 shapes, 1,500 panel entries, 4,000 points, 20,000 letters,
200 ids: message 992,282 bytes, view 992,352, checked in about 16 ms. Old forms at these limits: view 734,123 bytes,
9.5 ms. Figures in this item's comment of 2026-12-15T20:34Z.

## Test result

Run just now: `.venv/bin/pytest` 3,786 passed, 46 skipped; `leafpeek check-rules leafpeek/` exit 0; `tcw validate`
0 errors.

## What the plan or spec got wrong

- **The limits** were too high: the spec's "Limits" and the plan's step 3 now give the measured ones.
- **`tests/test_look.py`'s "nothing reads the look yet"** (the shared look's own non-goal) became untrue in this part,
  as planned; it now names the five files that read it.
- **`tests/test_logs.py`** waited for the old "sent something wrong" log line; it now waits for "drawing was refused",
  and still checks that no log keeps another player's name.
- **`tests/test_python_version.py`**: the two Kill Counter files are shown in the docs as an author writes them, so they
  are listed as exceptions to the future-import rule.

## Choices made where the documents were silent

- Places count from 1 (`panel 2` is the second entry); `sort.column` counts from 0, as the spec's field does.
- A `line` with neither tone nor colour is accepted and reads as neutral; old plugins in other languages could leave out
  a line's colour (it was green), and the kit still sends `#00ff00` for a `Line` without either.
- A row's `detail` is placed as "detail N"; an unknown kind reads "an anchor LeafPeek does not know" with the right
  article.

## Records changed

Taxonomy `ui-part` and `tone` (new, each relating to the other and to `look`); capabilities `apps/connect`,
`apps/overlay`, `apps/displays` and `host/manage-apps` (one sentence each). Comments: this item (the measurement), the
web app item (the contract files, letters as code points) and the overlay layout item (30 button windows in all, `read`,
marks).

## Rejections answered

None: this is the first round.
