# Progression Tracker says why it counts no EXP when the level is not read

The owner is away. Decisions he would normally make are made here and marked **(decided)**, with the reason; inferences
from the evidence are marked **(assumption)**.

## Capability changes

`plugins/progression-tracker` changes: while a session runs and EXP is not being counted because the level is not read,
the panel says so in a red line under "EXP gained" ("EXP not counted" or "EXP waits", Design). Nothing is added or removed. No taxonomy change: the change uses
existing terms (session, value, the status bar's level), and adds no feature or term.

## Problem

EXP counts only from accepted changes of the level-and-EXP group that include the level and are not the first value of the
stint (`leafpeek/helpers/exp.py:10`). The group is accepted as a whole (design 7.2), and when the level is not read the
group's `complete` rule (`leafpeek/builtin/status_bar.py:274-285`) can stand in for it only when:

- a level was accepted earlier in the stint (`leafpeek/engine/state.py:73`: no accepted value, no completion; design 7.2,
  "It needs an accepted level, so LeafPeek cannot start at such a level"), and
- the EXP percentage is at least 0.5% and the EXP needed for the level moved as one level or one level-up would move it
  (`status_bar.py:277` and `281-285`).

Otherwise nothing of the group is accepted, so no `exp_progress` comes, and the tracker's "EXP gained" stays where it was
(`leafpeek/plugins/progression_tracker/main.py:287`). Two cases follow:

1. **The level never read in this stint** (the 2026-12-14 case on Windows: digits 7 and 8 not learned). The game state
   holds no level, EXP or percentage at all (`state.py:131-133` lists only accepted units). A read-only replay on
   2026-12-14, feeding the real `GameState`, `ExpProgress` and `Tracker` 20 frames with the EXP rising and the level
   unreadable, gave the panel "EXP gained 0", "EXP per hour -", "time to level -", with the snapshot holding only
   `character_name`. With the level read in the first frame and unread afterwards, the same frames gave "EXP gained
   19,000", as the completion rule intends.

   Case 1 also lasts for good at levels 1 to 9 and 100 and above: `level_tiles` gives digit tiles only when there are
   exactly two (`leafpeek/builtin/status_bar.py:108-114`), so a level of one or three digits is never read, and no EXP is
   ever counted at it. Reading those levels is a separate item (Non-goals); the capability's Gaps line says so.
2. **The level was read, then stopped reading, and the completion rule cannot stand in** (after a level-up while the badge
   is unread, until the percentage reaches 0.5%; or a change it cannot explain). The accepted EXP stays the old one: its
   `read_at` stops moving (`state.py:281` moves it only when a reading is accepted or equals the accepted one), while the
   EXP in the picture still reads. After a level-up the EXP is not lost: once the percentage reaches 0.5% the change is
   accepted and counted in one lump, as an estimate across the level-up (`status_bar.py:277-285`, `leafpeek/helpers/exp.py:49-53`;
   design 7.2, "the EXP waits").

In both cases the panel shows a number, or 0, with no reason, and the player cannot tell LeafPeek's failure from a slow
session.

Plugins can already tell both cases apart from a healthy one: `state.areas` carries, per reader, why it read nothing in
the last picture (`leafpeek/engine/analysis.py:200-205`; `level_badge` for the level, `exp_text` for the EXP), and
`state.values` carries each accepted value with its `read_at` (`leafpeek/plugin.py:62-65`, `81-84`). The host already uses
the same two areas to notice a level that stays unread (`leafpeek/host/diagnostics.py:37-46`).

**Sweep** (repository-wide, 2026-12-14). Every program that shows EXP progress was checked for the same silent 0:

- The Progression Tracker: this item.
- `examples/exp_tracker.py:44-45` shows "Waiting for the status bar" when the game state has no EXP, which is case 1's wrong
  reason, and case 2 leaves its numbers stalled with no reason. It is an example program, not part of the product; left out
  of this item (see Non-goals) **(decided: the request names the Progression Tracker; the example is noted for the owner)**.
- The Debugger (`leafpeek/plugins/debugger/main.py:27`) shows each area's reason itself, so it already says the level is not
  read. The Market Analyzer does not use EXP.

## Goals

1. While a session runs, the Progression Tracker's panel says, in one plain short line, that EXP is not being counted (case
   1) or waits (case 2) because the level is not read, whenever that has lasted 5 seconds.
2. The line goes away as soon as the level reads again or the EXP is counted again, and when the EXP has not been read for
   more than 1 second (the status bar out of view).
3. Nothing else changes: the EXP count, the rates, the saved sessions, and what the tracker gives other programs.

## Non-goals

- Counting EXP without the level, or changing how the level is worked out (`LevelAndExp.complete`).
- Teaching LeafPeek new level digits (the level-digits item; docs/recordings.md, "A new level digit"), and reading levels
  of one or three digits (a separate item, "Read one-digit and three-digit levels on the status bar").
- Other reasons nothing is counted: the status bar out of view or covered, the game window gone or minimised (the session
  clock already leaves that time out), or a level-up whose EXP cannot be worked out (`exp_progress` with no amount; already
  a gap of the capability).
- Telling *why* the level does not read (a digit not learned, the mouse pointer, something else). The reader gives the same
  reason, `unreadable`, for a digit not learned and for the pointer (`status_bar.py:177-178`), so the panel cannot honestly
  name one **(decided)**.
- The tracker's `data()` for programs and web pages, and `sessions.jsonl` and `current.json`: unchanged **(decided: the
  request asks for the panel; a field for programs can follow if one asks)**.
- `examples/exp_tracker.py`'s "Waiting for the status bar" (sweep above).
- The panel while a session is paused or ended, or before one starts: no line. Nothing is counted then anyway
  **(decided)**.

## Design

**Wording (decided, after review round 1).** Two wordings, in the panel's red (`RED`, `main.py:17`), as their own row
directly under the "EXP gained" row:

- `EXP not counted: level not read` when no level has been accepted (`"level" not in state.values`, case 1): nothing of
  that EXP will ever be counted.
- `EXP waits: level not read` when a level has been accepted (case 2): the EXP may still be counted in one lump later,
  once the level reads or the percentage reaches 0.5% (Problem, case 2), so "not counted" would not be true.

The "EXP gained" number stays as it is: it is what was counted, and what is saved. Reasons: plain words, 31 and 25
characters (the panel's other rows are about 30). The Mac session's suggestion "(a digit is not learned yet)" is dropped
because the panel cannot tell a missing digit from the mouse pointer (Non-goals) **(assumption: the owner prefers a short
true line to a longer guess)**.

**When the line shows.** At each drawing (`Tracker.rows`), while the session runs (not paused, not ended):

- *the stretch*: the EXP reads (`state.areas` has `exp_text` with an empty reason), the level does not (`state.areas` has
  `level_badge` with a non-empty reason), and the tracker's accepted EXP has not been refreshed since the stretch began:
  there is still no accepted level (`"level" not in state.values`), or `state.values["exp"].read_at` is the same value it
  had at the stretch's first drawing.
- A stretch begins only at a drawing where the EXP reads. Once it has begun, the EXP may fail to read for up to **1
  second** (`exp_text` missing or with a reason) without ending it: a single bad picture of the EXP neither restarts the
  5 seconds nor hides a line that shows (decided, after review round 1). A picture in which the status bar is not found
  at all has neither area, and counts as such a picture too (decided in implement: it is the commonest single bad
  picture). After more than 1 second without the EXP read, the stretch ends and the line hides.
- The stretch ends at once whenever any other condition fails: the level badge reads, the level badge is missing while
  the EXP reads, the accepted EXP is refreshed (a new `read_at`; the completion rule standing in for the level refreshes
  it at every accepted or equal reading; in a picture without the EXP the next stretch begins only at the next picture
  where it reads), or the session stops running.
- The line shows once the stretch has lasted at least **5 seconds** by `state.time` (decided: the same wait the host uses
  before it records a level as unread, `diagnostics.py:20`; the mouse pointer may rest on the badge for a moment, and a
  held unusual change keeps `read_at` still for up to 3 observations, `state.py:20`).

`read_at` is only compared with itself, never with `state.time`, so the rule does not depend on the two being on one clock.
Any non-empty reason of the level badge counts (`unreadable`, `covered` or any later one), so a future cause is covered
without a change here **(decided)**.

**Area names.** The plugin keeps the two area names as constants (`LEVEL_AREA = "level_badge"`, `EXP_AREA = "exp_text"`),
and a test compares them with `status_bar.Level.name` and `status_bar.Exp.name`.

**Documents.** The capability record `docs/capabilities/plugins/progression-tracker/description.md` gains a sentence
saying the panel tells the player when EXP is not counted, or waits, because the level is not read; its Gaps line gains
that levels 1 to 9 and 100 and above are never read, so their EXP is never counted. design.md
7.2's sentence "It needs an accepted level, so LeafPeek cannot start at such a level" gains that the Progression Tracker
then says EXP is not counted. docs/plugins.md's Progression Tracker row gains the same in a few words.

## Acceptance criteria

All in `tests/test_progression_tracker.py` unless named otherwise; "the line" is a row whose text is exactly
`EXP not counted: level not read` (no accepted level) or `EXP waits: level not read` (an accepted level), as named, and
whose colour is `#ff5050`. Times are set directly to the stretch's first drawing plus the seconds named.

1. **Case 1.** Session running; `state.values` without `level` or `exp`; areas `exp_text` (reason `""`) and `level_badge`
   (reason `"unreadable"`). At 4.9 seconds after the first such drawing no line is present; at 5.0 seconds
   `EXP not counted: level not read` is present, and it is the row immediately after the row starting `EXP gained`.
2. **Case 2.** As 1, but `state.values` holds `level` and `exp`, with `exp.read_at` the same at every drawing: no line at
   4.9 seconds; `EXP waits: level not read` from 5.0 seconds, immediately after the `EXP gained` row, and never the
   `EXP not counted` wording.
3. **Completion working.** As 2, but `exp.read_at` changes at every drawing: the line never shows (checked over 20 seconds).
4. **No line when**, each over 20 seconds with everything else as in 1: the level badge's reason is `""`; there is no
   `level_badge` area; there is no `exp_text` area; `exp_text`'s reason is non-empty; the session is paused; the session
   has ended; no session has started.
5. **It goes and comes back.** In case 1, once shown, a single drawing with the level badge's reason `""` removes it; when
   the badge is unread again, it shows only after another 5.0 seconds.
5a. **One bad EXP picture.** In case 1: a drawing at 3 seconds with `exp_text`'s reason non-empty does not restart the
   stretch (the line shows at 5.0 seconds); once the line shows, drawings with `exp_text` unread up to 1 second after the
   last drawing where it read keep it shown; a drawing more than 1 second after that hides it, and when the EXP reads
   again the line shows only 5.0 seconds later. A drawing with neither area (the status bar not found) is treated as one
   with the EXP unread. A drawing with the level badge read, or with a new `exp.read_at` (case 2), still hides the line
   at once; a new `exp.read_at` in a drawing without the EXP starts the next stretch only at the next drawing where the
   EXP reads.
6. **Nothing else changes.** Every test in `tests/test_progression_tracker.py` that exists before this change passes
   unchanged, and in criteria 1 and 2 the `EXP gained` row and `data()` are the same as they would be without the line.
7. **Through the real game state.** A test feeds `GameState([status_bar.EXTENSION])` and the `ExpProgress` helper frames
   with the EXP rising (as in the Problem's replay), passing the tracker the snapshot and these areas: with the level
   unreadable in every frame the line shows after 5 seconds; with the level read in every frame it never shows; with the
   level read in the first frame only (the completion rule standing in) it never shows and EXP is counted. The frames
   raise the EXP percentage in step with the EXP, so that the EXP the level needs stays the same, as in play.
7a. **The area names.** `LEVEL_AREA` and `EXP_AREA` in the plugin equal `status_bar.Level.name` and `status_bar.Exp.name`.
8. Documents: the capability description and Gaps, design.md 7.2 and docs/plugins.md say what Design's last paragraph
   says.
9. `.venv/bin/pytest` passes; `.venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports 0 errors.
10. **In play (qa by use).** With a session running, LeafPeek meets the character afresh (another character, or the game
    started again) while the mouse pointer rests where the level badge appears, so the stint begins with the level unread
    (or, if the owner has or makes one, a character below level 10, whose level is never read): within about 5 seconds
    the panel shows the line, and moving the pointer away removes it and EXP counts again. On a normal session the line
    never shows. (Starting LeafPeek itself with the pointer on the badge does not work: Start
    session or Resume needs a click, and moving the pointer lets the level read.)

## Risks

- **A false line during an identity check** (design 7.4): nothing is accepted then, so `read_at` stays still. If the level
  is also unread, the line shows; EXP is in fact not counted then, so the line is true, if not the whole story. Accepted.
- **A frame rate so low that a held change outlasts 5 seconds** (3 observations over 5 seconds) would show the line for a
  moment while the EXP is being counted. LeafPeek captures several frames a second, so this needs a nearly stalled capture;
  accepted.
- **The `areas` names are reader names** (`level_badge`, `exp_text`), which a plugin now depends on. The host's diagnostics
  depend on the same two names; a rename would have to change both. The tests of criteria 1 to 7 use the plugin's own
  constants and would not notice a rename; criterion 7a's test, which compares the constants with the readers' names,
  would fail on one.
- **Browser pictures** (the server package item): the level was not read in Chrome's pictures (that item's comment
  20261205T220759Z), so there the line would show for the whole session until it is. A comment on that item says so.
- **The panel is hidden** (`shown` setting): the line is not seen, as nothing of the panel is. Not a defect.
