# Spec: description-font learns two touching letters as one entry, and the two letter tools share one grouping helper

Written 2026-12-14 with the owner away. Line numbers are at commit b3c177e (origin/main when this item started). Each
decision taken in the owner's place is listed at the end.

## Capability changes

- **Changed:** `tools/description-font`. Its gaps text says "Letters that touch (tt in Attack) are set aside". After this
  change a line whose name has two letters that touch is no longer set aside for that reason alone: when no candidate name
  fits the line with single letters, each word may take one adjacent pair of letters as one entry, the way `minimap-font`
  does. The pair is written to the letters file only when lines of two different names agree on its ink, like any letter.
  The status stays `Partial` (orange names, bold12 and letters seen in one name only are still gaps).
- No other capability record changes. `minimap-font` has no capability record; its changes here (W2 and the empty-word
  refusal) are refusals of inputs that no title of the maps table reaches through the command.
- No taxonomy term is added, changed or removed.

## Problem

1. **Touching letters.** `leafpeek description-font` sets aside any line in which two letters touch. `_words`
   (`leafpeek/tools/description_font.py` 83-100) refuses a line when any word has fewer pieces of ink than letters (98-99),
   and `_settle` (149-163) reports a line every candidate of which is refused so as "touching letters" (155-156). The known
   case is the `tt` of "Attack": the owner's picture report-item-20261213-184227 ("Wand Magic Attack Scroll: Greater") was
   not taken for this reason (bold-letters item, implement round 1, step 4). `minimap-font` already learns such a pair as
   one entry (`_units` and `_groupings`, `leafpeek/tools/minimap_font.py` 125-158; design section 9).
2. **Two copies.** `_words` and `_groupings` exist in both tools (minimap 99-158, description 83-123), with a comparison
   table above each (minimap 81-98, description 64-82) listing four differences: W1 (how few pieces a line may have), W2
   (fewer gaps than spaces), G1 (touching pairs), G2 (a new letter with a known pair's ink), and the shape `_groupings`
   returns. The earlier item decided to merge them once description-font learns touching pairs, because G1 and G2 then stop
   being differences.
3. **W2.** `minimap_font._words` does not refuse a line whose ink has fewer gaps than its text has spaces: line 110 takes
   `order[:spaces]`, which is every gap when there are fewer, and `learn` pairs words with pieces by `zip` (172), so the
   words left over are silently dropped. Checked: `_words(ink of "a", "a b")` returns one word, and `learn` over it returns
   a font without raising. `description_font._words` refuses (91).
4. **An empty word.** A text with two spaces in a row, or a space at its start or end, has an empty word. Checked today:
   `minimap_font.learn` over "a  b" (three pieces) fails with `ValueError: r must be non-negative` from `combinations`
   (139) — a traceback; over " ab" it stops with "its spaces are not the widest gaps", which is not the reason.
   `description_font._fits` returns None ("touching letters") for "Iron  Ore" over the ink of "Iron Ore", and fails with
   the same `ValueError` from `_groupings` (110) when the ink has enough gaps. Through the commands neither is reached
   today: no map title and no item name in the tables has an empty word (checked: 0 of 364 titles, 0 of 5,149 items), and
   both commands check the table before learning (minimap `titled_lines` 66-67; description `_settle` 151-153).

## Goals

1. description-font takes a line whose name has two touching letters, when exactly one candidate fits it in exactly one
   way with one adjacent pair of letters as one entry in some of its words, and learns that line's letters as it learns any
   taken line's. The pair itself is learned (written) when lines of two different names agree on its ink.
2. **Nothing learned today changes.** Every line taken today is taken the same way, every line reported "several fit" or
   "not in the table" today is reported the same, and so the letters and spacing learned from any set of lines that learns
   correctly today are the same. Only lines reported "touching letters" or "none fits" today can now be taken.
3. One shared module holds the parts both tools use: cutting a line into words, and grouping a word's pieces into its
   entries (single letters, and one touching pair). Each tool keeps only its own rules around it.
4. The shared cut refuses a line with fewer gaps than spaces (W2), in both tools, and refuses a text with an empty word with
   a plain message naming the text.
5. The merge satisfies Codex's three conditions (request): the shared grouping reads `known` as it goes; a test compares
   results before and after the merge, recording exceptions by type and message; its expected file is written from inside
   the tests and is small.

## Non-goals

- Learning orange (+N) names, (F)/(M), bold12, or more than one touching pair per word (minimap-font allows one per word;
  so does this).
- Changing minimap-font's learning, other than the W2 and empty-word refusals.
- Changing what "touching letters", "none fits" and the other report reasons say about a line that is still not taken.
- Reading names with a pair: `Font.texts` (`leafpeek/engine/glyphs.py` 212-245) already matches entries of any length, so a
  learned pair reads with no reader change. `Font.read` (247-260) is not used for bold names.
- Running the tool over the Windows pictures: they are on the Windows PC (see Verification in the plan).

## Design

### Touching pairs in description-font

- **Two passes per line.** `_settle` first tries every candidate as today (single letters only). Only when no candidate
  fits that way (today's "touching letters" and "none fits") does it try every candidate again allowing one touching pair
  per word. The line is taken when exactly one candidate fits in exactly one way in the second pass; when the second pass
  finds more than one, the line is "several fit"; when it finds none, the line keeps the reason the first pass gave. This
  is what keeps goal 2: a line that fits in the first pass never reaches the second.
- **In the second pass,** `_words` allows each word one piece fewer than its letters (one pair), and each word is grouped
  as minimap-font groups it: every grouping of single letters, and only when there is none, every grouping with one adjacent
  pair as one entry.
- **A pair** (minimap-font's rules, moved into the shared module unchanged): exactly one piece; not the ink of any known
  entry; wider than each of its letters that is known. A new single letter never takes a known pair's ink (G2). "Known"
  here is, as today, the letters known plus those the line's earlier words placed.
- **Learning a pair.** A pair is an entry like a letter: `_agreed` learns its ink when lines of two different names show
  it, `_gaps` and `spacing` give it a `before` and an `after`, and it is written in the letters file under its two
  characters. `_run` prints learned pairs on a line of their own ("two letters that touch, learned as one entry: 'tt'"),
  and the letters count and list exclude them, so the existing lines read as today when no pair is learned.

### The shared module

`leafpeek/tools/letter_groups.py`, used by both tools:

- `words(ink, text)`: the pieces of each word and the gaps between words, or a reason (text) why the line cannot be cut:
  fewer gaps than spaces (W2, new for minimap-font), or the spaces not the widest gaps. Raises `EmptyWord` (a `ValueError`)
  naming the text when it has an empty word. It does not count pieces against letters: each tool keeps its own check (W1,
  below).
- `groupings(ink, runs, word, known, pairs=False)`: a generator of every grouping of the word's pieces into its entries,
  each a list of (entry, first column, one past the last); with `pairs`, every grouping with exactly one adjacent pair
  (minimap-font's `_groupings` today). It looks in `known` each time it tests a grouping, never in a copy.
- `settled(ink, runs, word, known)`: every grouping of single letters, and only when there is none, every grouping with one
  pair. Also a generator, also reading `known` as it goes.

What stays in each tool:

- **minimap-font**: `_words` is its whole-line check (W1: refused when the line has fewer pieces than its letters less one
  per word, before the shared cut, as today) and the shared `words`; `_groupings` is a generator over the shared one that
  gives today's `(inks, gaps)`, passing `known` through; `learn` uses `settled` and stops with a message for each refusal:
  today's for the widest-gap refusal, and new ones for W2 and the empty word.
- **description-font**: `_words` is the shared `words` and its own per-word check (W1: refused when a word has fewer pieces
  than its letters, or than its letters less one in the second pass); `_groupings` is the shared one; `_fits` uses
  `groupings` in the first pass and `settled` in the second.
- W1 stays a difference, deliberately: it decides which refusal message minimap-font gives, and which report reason
  description-font gives, and making them alike would change both. The comparison tables are replaced by one comment above
  each tool's `_words` saying what is shared, what stays, and why.

### The empty word

The shared `words` raises `EmptyWord` with "{text!r} has an empty word (two spaces in a row, or a space at its start or
end)". minimap-font's `learn` turns it into its usual stop (`SystemExit`, the message, "nothing was written"), as it does
its other refusals. description-font's `_fits` lets it through as a `ValueError` with that message; through the command it
cannot be reached, as `_settle` takes only names of the item table.

### Proving the merge changes nothing

- The merge is its own step, after the pairs and the refusals are in place. Before it, a characterisation test
  (`tests/test_letter_groups.py`) writes `tests/fixtures/letter_groups_expected.json` when run with
  `LEAFPEEK_WRITE_EXPECTED=1`, inside pytest, so `tests/conftest.py` guards the write. It is committed; after the merge the
  same test, run without the variable, must find the same results.
- Its cases are function-level, on inks made from small synthetic letters drawn by the test (not the template files, so a
  template change never breaks it): `_words` of each tool, `_groupings` of each tool (minimap with and without `pairs`),
  description `_fits` in both passes, minimap `learn`, and description `learn`. Each result is recorded as placements
  (entry, first column, one past the last) and counts, never as ink pictures; letters files as their entries, ink sizes,
  pixel counts and spacing; every exception as its type and message.
- A test changes `known` while the shared generators are running and checks that the next grouping sees the change.

### Checking against the owner's pictures

Before and after, the learner runs over every name line the data folder's recordings and task results give, read only,
and over the committed name lines; the letters learned (entries, inks and spacing) and each line's outcome are compared.
The data folder of the Mac holds no `samples/bold14` folder and none of the Windows report pictures (they are on the
Windows PC), so the counts reported are those of the committed Windows name lines and the Mac's own pictures.

## Acceptance criteria

1. A test line "Magic Attack"-style (drawn by the test, the second `t` of Attack moved against the first) whose other
   letters are known is taken by `learn`, and its `A`, `a`, `c`, `k` placements are those of the drawing; the pair `tt` is
   learned when two different names show the same pair ink, and not when one name does.
2. A line two candidates fit with single letters is "several fit" exactly as before even when a pair would also fit; a line
   with touching letters and nothing known around them is not taken.
3. A pair with a known letter's ink, a pair of two pieces, and a new letter with a known pair's ink are refused in
   description-font as in minimap-font (tests on description `_fits`).
4. `minimap_font.learn` over a line with fewer gaps than spaces stops with a message naming the text and saying so; both
   tools refuse "a  b"-style texts (two spaces, a leading space, a trailing space) with a message naming the text and the
   empty word: minimap-font with `SystemExit`, description-font `_fits` with a `ValueError`. Each has a test.
5. `leafpeek/tools/letter_groups.py` holds `words`, `groupings` and `settled`; neither tool has its own copy of the cut
   loop or the `combinations` loop (checked: `combinations(` and `order[:spaces]` appear only in `letter_groups.py` among
   the two tools and the module).
6. `tests/test_letter_groups.py` passes against the expected file written before the merge (the commit before the merge
   holds both); the file is under 100 KB; a test shows the shared generators read `known` as they go.
7. Over every name line of the data folder and the committed lines, the letters and spacing learned are the same before and
   after, and no line taken before is reported otherwise; the counts are given in the implement round.
8. The existing tests pass, with only these changed: `test_letters_that_touch_are_set_aside` (its line now has a pair, and
   is reported "several fit" rather than "touching letters", since nothing is known around it) and the minimap `_words`
   check that compares with None (it now gives the reason).
9. The `tools/description-font` capability, design section 9 and docs/recordings.md say that touching letters are learned
   as one entry when nothing fits without one. `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.

## Risks

- **A wrong name taken through a pair.** A line no name fits with single letters is sometimes a picture labelled with the
  wrong row. A pair gives a wrong name more ways to fit. Guarded as minimap-font's are (one pair per word, the pair rules,
  exactly one candidate in exactly one way), and by the two-names rule before any letter is written; a wrong ink then
  meets the known letters and stops the run with `Clash` rather than writing. The comparison over the owner's pictures
  checks this did not happen there.
- **G2 now applies to description-font.** It fires only when `known` holds a pair, which never happens today, so it
  changes nothing learned today; once a pair is learned it refuses a new letter with the pair's ink, as minimap-font does.
- **The expected file could pin a mistake.** It is written from the code just before the merge; the tests of the earlier
  steps are what say that code is right.
- **Windows not checked.** The Attack picture is on the Windows PC; the change is proved on drawn lines here, and the
  Windows run waits for a Windows session (named in the plan's Verification).

## Decisions taken without the owner

- **Pairs only when no candidate fits without one** (two passes), so that nothing taken today changes, rather than
  minimap-font's per-word fallback for every line, which could turn a taken line into "several fit".
- **W1 stays each tool's own check**, outside the shared module, so that no refusal message or report reason changes.
- **The empty word is a `ValueError` subclass** in the shared module; minimap-font turns it into its usual stop; in
  description-font the command cannot reach it, so it is left as the exception.
- **The characterisation test stays** after the merge, on synthetic letters, as a guard for the shared module.
- **Learned pairs are printed on their own line** in `description-font`'s output.
