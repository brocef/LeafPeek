# Plan: the LeafPeek server (epic)

The spec's status section explains why only part of the epic is built now. This epic is split into four child items.
Three are built now, in this order; the fourth holds the rest until the owner chooses how pictures are taken.

## Steps

1. **The design says that LeafPeek will provide a server** (this item, done first, since the owner decided it on
   2026-12-05 and CLAUDE.md asks for the design to follow decisions).
   - Change `docs/design.md`: section 1 "What LeafPeek is not" (line 36), section 2 "Sending pictures and results
     elsewhere" (line 111) with the spec's new wording, section 12.5 "The parts and where they run" (line 1148),
     section 18 (a new open question: pictures from browsers are video frames). Change `docs/displays.md` lines 5-6.
   - Done when: `grep -n "does not provide the web application\|has no server of its own" docs/design.md
     docs/displays.md` finds nothing, and the new text names this item.

2. **Child: a check of browser pictures with the real game.** Creates `leafpeek/tools/browser_check.py` and its
   page, registers `leafpeek browser-check` in `leafpeek/cli.py`, adds `tests/test_browser_check.py`, and a
   section in `docs/server.md` (new) on how to run it. Done when its tests pass and the agent has run it on a
   window showing a recorded frame (the game is closed).

3. **Child: the host process.** Creates `leafpeek/host/process.py`, registers `leafpeek host-process` in
   `leafpeek/cli.py`, adds `tests/test_host_process.py`, documents the messages in `docs/displays.md`. Done when
   the spec's criterion 12 passes.

4. **Child: tolerant reading, measured offline.** Creates `tools/measure_tolerant_reading.py` (a measuring script,
   not part of the package) and a report, `docs/findings-browser-pictures.md`. Changes no reader. Done when the
   report gives, for the status bar, the share of pictures read correctly and wrongly from simulated Chrome pictures
   of the recordings in the data folder, with the blocks lined up and one pixel off.

5. **Child, held: the rest of the server** (spec parts 3 to 7, with the deferred review findings). Stays at request,
   blocked on nothing but the owner's choice, which is recorded in its request.

Each child goes through its own stages. Steps 2 to 4 do not depend on one another; they are done one at a time,
in the order above.

## Documentation Sync

The project's agent guide declares no documentation entries. The documents this epic changes are named in the
steps: `docs/design.md` and `docs/displays.md` (step 1), `docs/server.md` (step 2), `docs/displays.md` (step 3),
`docs/findings-browser-pictures.md` (step 4), and the capabilities and taxonomy records declared in
`capabilities.yaml`, written by the child that builds each.

## Verification

Tests cannot check what Chrome delivers with the real game: the owner runs `leafpeek browser-check` with the
game open and sends the result; the finding is written into `spec/browser-capture-findings.md`.
