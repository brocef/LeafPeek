# Spec: learn the bold description letters from Windows pictures, which label themselves

## Capability changes

- **Changed** `reading/item-descriptions`: on Windows (the `windows` font set) the description's name is read, so a
  description is read at all; the rest of an equipment description stays as it is on Windows today (below, Non-goals).
- **New** `tools/description-font`: `leafpeek description-font` learns the bold name letters of a font set from pictures,
  naming each picture's item itself from what the picture shows, and writes the set's overlay.
- **Changed** `tools/development-reports` (development mode): while the owner plays, LeafPeek keeps the name line of each
  description it could not read whose item it knows, as a sample for the tool. Nothing else is kept.

## Problem

The descriptions reader reads the name first and gives up when it cannot (descriptions.py:225-228: `_name(one)` None gives
`unreadable`). `_name` matches the name's ink with `_bold(14)` (descriptions.py:113-129), whose letters are `bold14.json`
merged with the font set's overlay (`Font.load` through `_bold`, descriptions.py:73-77; `overlaid`, glyphs.py:57). There is
no `templates/windows/bold14.json` (the folder holds `mesos`, `minimap` and `names`), so on Windows the Mac's letters are
used and no Windows name matches them: in a Windows report the "E" of "Earring" matches and the "a" after it already differs
(its strokes are 2 pixels wide). Drawing the letters with Windows' arialbd.ttf does not reproduce the game's smoothing
(request; Windows part 4's probe). So on Windows no description is read, in the inventory, NPC shops or player shops.

Labelling 20 to 40 pictures by hand was the plan; the owner asked (2026-12-13) for a way that needs no picture of each item.

What the kept pictures show (a read-only survey of the 17 Windows pictures with a description, 2026-12-13):

- The description's dot is found in all but two (the pointer covered it: its own item). The item hovered is the shop row or
  inventory slot holding the point (dot x - 9, dot y - 38) at the interface's scale, in every picture with a dot that the
  screen's edge did not push.
- **12 of the 17 name their own item** (by the survey's looser rule, which also took a covered row's prefix; step 2 counts
  again with this spec's stricter one), from that row's text read with today's Windows letters, which work: a whole name
  (Fairy Wand, Lollipop) or a shortened one whose prefix fits one table name (King Slime Balloon) or several tiers of a
  scroll ("Earring Crit. Damage Scr..." fits 4: Normal... Chaos). A tier is settled when exactly one candidate fits the
  letters already learned from the other pictures. Item picture fingerprints name almost none (scroll pictures are shared).
- The name's exact-white ink splits at spaces (gaps 5 to 7; between letters 1 to 3); a letter's ink is the same in every
  picture; once, two letters touch ("tt").
- A dry run of `minimap_font.learn()`'s approach on 15 names learned 43 letters with no clash: `' . :`,
  `ABCDEFGHIJKLMOPSTUVW` and `acdeghiklmnoprstuvyz`, enough for 2,460 of the table's 5,139 names. Still missing, by use in
  names: R b w f - N x ( ) Y 0 q Z Q j, the digits, & , / ! + %. (That count allowed any letter gap anywhere, as the
  minimap's letters do; bold14's letters are placed by each letter's own `before` and `after`, so a name also needs the
  spacing of each pair of neighbouring letters to be known: fewer names, counted again at step 4.)
- How bold letters are placed (`Font.texts`, glyphs.py:229-237): a letter's ink starts at `pen + before`, and the pen
  then moves by `before + width + after`. A picture shows only `after` of a letter plus `before` of the next, for each
  pair of neighbours. The survey found every pair it saw consistent across pictures.

## Goals

1. `leafpeek description-font --font-set windows SOURCE...` learns bold14 letters from recordings, captures, report
   folders and kept samples (goal 3), and writes `templates/windows/bold14.json`. Each source picture names its item itself:
   - the item is the hovered shop row's or inventory slot's (the point above), read from its text: a whole name, or a
     name shortened with "..." and every table name its text before the "..." begins. A row whose text the pointer or box
     covers gives no prefix: a letter cut in half can read as another (half an "m" as "n", "E" as "F"), which is why the
     row reader refuses such a line (player_shop.py:244-266); the row is found by its place in the list
     (`NAME_TOP`, `PITCH`, `ROW_PLACE`, player_shop.py:66-68), since a covered row has no reading;
   - a candidate is taken only when exactly one candidate's text fits the line with the letters known so far (learning
     repeats until nothing changes, as minimap-font does); a line no candidate fits, or more than one fits, waits and is
     reported; only names in the item table count;
   - a line whose letters touch (no grouping fits) is set aside and reported, never guessed;
   - spacing is learned as the gaps between neighbouring letters (`after` of one plus `before` of the next): the learner
     solves these for every letter, reports any pair seen with two different gaps (and writes nothing then), and learns
     the space's width from the gaps between words instead of assuming the Mac's 4;
   - a picture whose description box touches the frame's edge (where the game pushes the box, so the hovered point is not
     the row's) is not used; nor one whose box shows two dots (a worn item beside it) unless the dot used is the hovered
     item's (`_line_left`, descriptions.py:199-216);
   - nothing is written when a letter would get two different inks, or a pair two different gaps, or a linked group's
     gap equations have no solution (kerning would show this way); the report then names the pictures and the letter or
     pair; `--dry-run` writes nothing;
   - a letter's ink is taken only when two lines with different names agree on it (a wrong label is rarely repeated with
     another name; a wrong letter read the same way on every frame is not caught by repetition alone);
   - each run solves the spacing again from every source, and the committed crops (criterion 3) are always a source, so
     a later run that links two groups never clashes with an offset an earlier run picked;
   - a run that takes no line writes nothing (an overlay leaving out every letter would break every Windows description);
   - the overlay lists every shared letter not learned as left out (as minimap-font's does), so Windows never falls back to
     a Mac letter.
2. With that overlay, the descriptions reader reads on Windows the names of the pictures the tool learned from, and the
   crossover set reads exactly as before.
3. **Samples kept in play.** In development mode only, when a frame's description name is not read but its hovered item is
   known as in goal 1, LeafPeek keeps the name line: the exact-white ink of the description's first line only, as a picture of two
   colours (the box is see-through, so a colour crop could carry other players' words), with the hovered row's text and candidates, under `samples/bold14/` in the
   data folder; at most one per distinct set of candidates and line ink (a hash), and at most 500. The tool takes that folder as a source. The owner does
   nothing for this.

## Non-goals

- bold12 (the stat values of equipment, such as "Gloves", "Fast", "+65"): also wrong on Windows (no stat value read in any
  Windows equipment description), but their texts are not the hovered row's; filed as its own item.
- A description whose dot the pointer covers (leafpeek.work/2026-12-13-descriptions-find-a-description-whose-dot-the-mouse-
  pointer-covers-..., the Mac session's).
- Naming a shortened shop row from the description shown for it (a later item).
- requirements.json lacks a "9", so "90" is never read (not Windows): filed as its own item.
- Names not in the item table (Iron Truncheon): on Windows they give no name (Design, "Only table names on Windows").
- The requirements and stat-change letters on Windows (comment 20261213T020531Z): moved to the bold12 item, whose
  pictures decide them.
- Deleting samples once used: they stay, at most 500, until a person deletes them.
- Touching letter pairs such as "tt": set aside and reported; learning them as one entry is a later item, after the
  minimap's pairs item settles the way.

## Design

- **The tool** follows `leafpeek minimap-font` (minimap_font.py): `_run` with `tool_font_set` (refuses without
  `--font-set` on Windows, glyphs.py:112), `start` from the set's own overlay only (learned from its own pictures alone),
  `learn` grouping each word's ink pieces into letters, `write_letters(..., left_out_missing=True)` (glyphs.py:97). The
  letters are bold14's form (rows with `before`/`after`), so the learner records each letter's spacing as the gaps it sees
  allow (Goal 1), words cut at the candidate's own spaces (as minimap_font's `_words` does), and the space's width as a
  `" "` letter of the overlay (a flat letters file keeps no other key: glyphs.py:77-78, 89-93).
- **Finding the line and its item** uses the reader's own code: `_dot()`, `DOT_AT`, `NAME` and the exact-white ink of
  `_name` (descriptions.py), the player-shop and shop readers' rows (`place`) and the inventory's slots for the hovered
  point, at the area's scale. Orange names (+N) and "(F)/(M)" are left to later pictures (none seen); the tool learns from
  white names only and says so.
- **Samples** are kept by a step after the readers, like learning (`leafpeek/engine/learning.py`, design 6.5 "Learning"):
  only when the engine is given `keep_samples` (development mode), only on the `windows` font set, only when `descriptions` is
  `unreadable` because of the name and goal 1 names candidates. A sample is a PNG of the name line (1x) and a JSON with the
  row text and candidates, written with the data folder's usual helpers. Finding the line and its item lives in
  `leafpeek/builtin/descriptions.py` (not in the tool, which the engine must not import), works from the readings and
  areas the engine already has (no second `analyse`), and is called at most once per distinct name line. The host turns it
  on as it turns on `keep_last_picture` (host.py:77-78: when there is a collector, which only development mode gives).
- **Side effect, wanted:** once names read on Windows, learning (learning.py, `_descriptions`) starts recording item
  pictures from Windows descriptions, as it does on the Mac.
- **The space:** `_bold` adds a space of the Mac's width (descriptions.py:76); it keeps a `" "` the font already has (the
  shared file has none, so the Mac is unchanged), so the overlay's learned width is used.
- **Only table names on Windows:** `_name` today returns a single reading even when it is not in the item table
  (descriptions.py:124-128), and learning would then save it as a new seen item with a picture (learning.py:70-91). On the
  windows set, `_name` takes a name only when `items.known` holds for it; on crossover nothing changes.
- Every learned letter is 13 rows high, as `_name` takes the height from the first letter (descriptions.py:115).
- **Docs:** docs/items.md or design 9 ("the windows overlays so far") names the new overlay and the tool; docs/recordings.md
  names `samples/` and that agents run the tool over it.

## Acceptance criteria

1. (Run by hand on the Windows PC, since the pictures are the owner's data, not the suite's.)
   `leafpeek description-font --font-set windows --dry-run` over the 17 kept pictures (the request's list) prints the
   letters learned, as many as step 4 records (the survey's 43 came from a looser rule, so no floor is set), names each picture's item or why it was not taken (pointer on the dot; touching
   letters; several candidates fit; not in the table), and writes nothing. Without `--font-set` on Windows it refuses.
2. Without `--dry-run` it writes `templates/windows/bold14.json`, and the overlay lists every shared letter not learned as
   left out.
3. Committed fixtures: the name lines' exact-white ink (1x pictures of two colours, no other part of a frame; a test
   checks each holds only two values) of the pictures learned from, each with its name.
   A test reads each through `_name` with the windows set and gets its name; the same crops with the crossover set give
   None (as today).
4. A test on drawn lines, drawn with spacing unlike the Mac's (letters with their own `before`/`after` and a space of 5):
   learning from them and reading the same names back gives the names; a name made of learned letters in pairs never
   seen together reads when its letters are in one linked group, and gives None (never a wrong name) when it joins two
   groups; a line two candidates fit equally is not taken; a
   line whose letters touch is set aside; a letter seen with two inks, or a pair seen with two gaps, writes nothing; a name
   not in the table is not taken; a box touching the frame's edge is not used.
5. The crossover set's bold14.json has the SHA-256 it had before this item (stored in the test), and every existing
   descriptions test passes.
6. Goal 3: in development mode on the windows set, a frame with an unread name over a known row keeps exactly one sample
   (the line's ink and its JSON); a second frame of the same name keeps no second one; outside development mode, or on the
   crossover set, nothing is kept; the 501st distinct sample is not kept. The picture holds only the first line's exact-white ink, in two colours. On the windows set, a
   line drawn with one wrong letter gives `unreadable` and learning records no new item.
7. On the Windows PC, with the game open, hovering a scroll in a player shop whose name uses only learned letters shows its
   name in the Debugger (the owner's everyday use; qa by use).

## Risks

- The hovered point is wrong where the screen's edge pushes the box (seen once): pictures whose box touches the frame's
  edge are not used, a line is taken only when exactly one candidate fits, and every picture taken is reported with its
  name, so a person can see a wrong one before the overlay is committed.
- If Windows placed letters at fractional positions, one pair would show two gaps, and no `before`/`after` would fit: the
  learner then reports the pair and writes nothing. The survey saw no such pair; if step 4 finds one, the reader needs a
  gap tolerance for the windows set, and this item says so and stops there rather than guessing.
- Many letters need more pictures (goal 3 gathers them in play); until then names with missing letters stay unread, never
  misread, since missing letters are left out.
- Touching letters ("tt") may be common in some pairs; a later round may teach pairs as one piece, as names' letters do.
