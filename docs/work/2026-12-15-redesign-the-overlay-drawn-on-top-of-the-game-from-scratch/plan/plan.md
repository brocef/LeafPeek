# Plan: the overlay, redesigned

This item is carried out through six child items, in the order below. Each child plans its own steps in detail when it
reaches plan; this plan fixes their order, what each must deliver, and what proves it. Spec: `../spec/spec.md`; the
shared look: `../spec/foundation.md`.

## Step 0. The owner approves the mockups

- **Does:** the owner opens `spec/mockups/index.html` and answers the spec's three questions (leaf corner, cards on the
  left, dark only), and the web item's two.
- **Files:** none here; answers go in a comment on this item, and any change to the mockups is made in `spec/` before
  step 1 starts.
- **Done when:** a comment records the owner's approval. No child moves past request before it.

## Step 1. The shared look (child 1)

- **Files:** new `leafpeek/look/look.json`, `leafpeek/look/__init__.py`, `leafpeek/look/look.css` and
  `leafpeek/look/mark.svg` (generated), `leafpeek/look/build.py` (writes them and `docs/look.md`'s tables from the JSON),
  `tests/test_look.py`, `docs/look.md`; `pyproject.toml` so the JSON, CSS and mark are packaged.
- **Done when:** spec criteria 1 and 2 have tests that pass (the second only for files changed so far; it is turned on
  for all of `leafpeek/host/` and the canvases in step 4).

## Step 2. Canvas drawing (child 2)

- **Files:** `leafpeek/overlay.py` (new fields only: corner radii, border, dash; a `measure` hook),
  `leafpeek/platform/mac/overlay.py`, `leafpeek/platform/win/drawing.py`, `leafpeek/platform/win/overlay.py`,
  `leafpeek/platform/base.py` (the canvas's `measure`), tests `tests/test_win_drawing.py`, `tests/test_mac_overlay.py`.
- **Done when:** old shapes draw exactly as before (existing tests pass unchanged); new rounded surfaces, dashes and
  dots have picture tests on Windows' pure drawing; both canvases' `measure` agree within 10% on a fixed set of
  strings; the Windows message test (design section 2) passes. Reviewed by a person as a platform-layer change.

## Step 3. UI parts and tones in the protocol (child 3)

- **Files:** `leafpeek/plugin.py` (parts, `tone`, `Outline`, `Label`), `leafpeek/host/plugins.py` (checking parts,
  converting old rows and colours), `leafpeek/overlay.py` (tone on shapes), tests: new `tests/test_plugin_parts.py`,
  and `tests/test_plugins.py`; `docs/plugins.md` "Writing one" and "In another language".
- **Done when:** criterion 8 has a test (the unchanged Kill Counter); every part in `foundation.md` section 6 round-trips
  from the kit to the host's view as JSON; an unknown `type` is dropped with one log line, never a crash.

## Step 4. The new overlay layout (child 4)

- **Files:** `leafpeek/host/screen.py` (rewritten around dock, cards and notices), new
  `leafpeek/host/overlay_layout.py` if the layout is split out, `leafpeek/host/host.py` only if the view needs the
  gain-message box's place, tests in `tests/test_host.py` and `tests/test_run.py` (where `Screen` is tested today) and a
  new `tests/test_overlay_layout.py`.
- **Done when:** criteria 3, 4, 5 and 7 have tests with a 1366 × 768 test view and the three built-in plugins' recorded
  drawings; the hex search of criterion 2 covers `leafpeek/host/`; `overlay.json` from today is still read.

## Step 5. The new settings window (child 5)

- **Files:** `leafpeek/host/settings_window.py`, `leafpeek/host/screen.py` (its `Controls`), `leafpeek/host/targets.py`
  only if a target changes, tests `tests/test_settings_window.py`.
- **Done when:** criterion 6 has a test; every button today's window has is still reachable; the remote overlay's
  answers ("on the computer that runs LeafPeek's core") are unchanged. Can be built beside step 4.

## Step 6. The built-in plugins (child 6)

- **Files:** `leafpeek/plugins/debugger/main.py`, `leafpeek/plugins/progression_tracker/main.py`,
  `leafpeek/plugins/market_analyzer/main.py`, `leafpeek/devtools/development/tasks.py` and `menu.py`, and their tests.
- **Done when:** no colour hex in `leafpeek/plugins/` outside a game colour (a test); their panels match the approved
  mockups in a QA pass.

## Documentation Sync

Done as the last part of each child, for what that child changed:

- `docs/design.md` 12.8 (shapes, dock, cards, settings window) and 12.5 (the settings window's list; plugin rows) —
  steps 2 to 5.
- `docs/plugins.md` — the first paragraph (what a player sees) in steps 4 and 5; "Writing one", the settings section
  and "In another language" in step 3.
- `docs/displays.md` — the view's parts, step 3.
- `docs/look.md` — new, step 1.
- Taxonomy: `look` and `ui-part` added, `overlay` and `settings-window` reworded — steps 1, 3, 4, 5.
- Capabilities records named in `../capabilities.yaml` — steps 4 to 6; `tools/settings-window`'s gap narrowed to
  "text settings are edited in the file".
- `README.md`'s overlay picture is the separate item `2026-12-15-a-picture-of-the-overlay-for-the-readme-…`; tell
  its owner when step 6 lands so the picture is taken of the new look.

## Verification

What the tests cannot check, done by the owner in QA after step 6 (the QA plan comment on this item):

- How it looks over the real game on both computers, windowed and in borderless full screen.
- That the keyboard never leaves the game while using the dock, cards and settings window.
- That text and chips stay readable over bright and dark maps and the white chat box.
- The Mac's many button windows staying in order while cards fold and move.

## Coordination

- The web item's children 1 and 2 are blocked by this item's children 1 and 3.
- The 2026-12-08 plugin-architecture item (paused at spec) should adopt `foundation.md` section 6 as its list of UI
  parts before step 3 is planned; the orchestrator records that there.
