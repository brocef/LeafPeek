# Windows bold letters: learn F, L, M, b and p from the name samples kept in play

## Capability changes

`reading/item-descriptions` changes: on Windows, names that use F, L, M, b or p (with the letters already learned) now
read. No new capability.

## Problem

On Windows the descriptions reader reads a name only when every letter in it has been learned. 20 letters are learned so
far (`templates/windows/bold14.json`). The owner's play on 2026-12-14 kept 9 samples of names it could not read. A dry run
of `leafpeek description-font --font-set windows` over them takes 7 lines and learns 5 more letters: F, L, M, b and p.

## Goals

1. `templates/windows/bold14.json` holds 25 letters, `. : C D E F L M S a b c d e g h i l m n o p r s t`, with no letter
   lost and nothing else in the file changed except the five new entries and the left-out list.
2. The six new name lines (Orihalcon Arbion, Meba, Cape INT Scroll: Chaos, Leather, Fragment of Magic, Firewood) are
   committed in `tests/fixtures/windows/bold14/` with their names in `names.json`, so later runs keep the letters without
   the owner's data folder.

## Non-goals

- G, or any other letter the samples do not show in two names.
- The tool's code. This item only runs it, as `docs/recordings.md` says.
- The space's width: these samples do not settle it, so the Mac's 4 stays.

## Design

As `docs/recordings.md` says ("The bold letters of descriptions' names"):

1. Check each name taken against its picture by eye. Done on 2026-12-14: each of the six pictures shows only its item's
   name, in white on black, in two colours.
2. Copy the six sample pictures into `tests/fixtures/windows/bold14/` under the names' file forms (as the existing ones),
   with their names in `names.json`. They are the samples' own pictures, already only white ink.
3. Run the tool without `--dry-run`, from the committed lines alone (no data-folder source), and check that it gives the
   same 25 letters as the dry run over the samples: the committed lines must be enough.
4. The existing tests that read each committed crop with the windows set (`tests/test_windows_bold.py`) cover the new ones
   through `names.json`.

## Acceptance criteria

1. `leafpeek description-font --font-set windows --dry-run`, with no source, prints 25 letters, new none, lost none, and
   every committed line taken.
2. `templates/windows/bold14.json` lists the 25 letters, and the Mac's other letters as left out.
3. Each new crop reads its name through `_name` with the windows set, and gives None with the crossover set; each holds
   only two values (the existing tests, through `names.json`).
4. The whole suite passes on Windows and on the Mac; the crossover set's bold14.json is unchanged (its SHA-256 test).
5. In play on Windows, a description named only with the 25 letters shows its name in the Debugger (qa by use).

## Risks

- A wrong letter learned would make wrong names possible. Guarded by the tool's rules (two names must agree on a letter's
  ink) and by `_name` taking only names the item table has.
- The left-out list shrinks; a letter wrongly left in would read as the Mac's. The test of left-out letters covers it.
