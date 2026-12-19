# Implement round 1

Branch `potlon`, worktree `.claude/worktrees/potlon`. Nothing changed in `leafpeek/platform/`, the dependencies, the table files or
`web/`. `tests/browser_like.py`, `tests/chrome_like.py` and `tests/test_browser_gains.py` are untouched.

## What was done

- **The letter table:** `Font.lit_from` in `leafpeek/engine/glyphs.py` works out, from the font itself, which letters a bright
  background can make look like another, and with how many pixels.
- **The correction:** `_put_right` in `leafpeek/builtin/gain_messages.py`, used by `_item` only for a name that no item has. It tries a
  smaller letter only where the added ink has no shadow, with at most 3 added pixels in the name, and answers only with the one known
  name that results.
- **The names rule:** `alike` in the same file, asked by `_same` in `leafpeek/helpers/gains.py`.
- **The font set:** the engine (`leafpeek/engine/loop.py`) runs the helpers with the font set of the picture. Before, a helper always got
  the Mac's.

## Tests

- **Before the code,** 37 of the 63 new cases failed: 17 of 23 in `tests/test_gain_lit_letters.py` and 20 of 40 in
  `tests/test_gains_names.py`. The others check what must stay. Until `alike` existed, the second file ran with today's rule (kind and
  count) in its place.
- **Broken on purpose,** in a copy outside the repository, with these two files and `tests/test_gains.py`:
  - the shadow check left out: 2 failed (the name with its shadow, in both font sets);
  - "exactly one" left out: 2 failed (the name that fits two items, in both font sets);
  - the names rule left out: 3 failed (the two about an item out of sight, and the two items one letter apart).
- **Now:** 939 passed, 3 skipped, 0 failed, in one process: the two new files, gain messages, gains, the Progression Tracker, the
  Debugger, the browser gains and share, the font sets and Windows letters, the names' font, curly apostrophes, capital I in both
  shops, learning, reading privacy, the start set and the sizes recording.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings. The full suite was not run; the orchestrator runs it.

## Before and after, on all 86 recordings (7,028 pictures)

**LeafPeek's own capture.** Of 5,203 readings (3,685 EXP, 1,029 meso and 489 item lines) two changed, the two wrong names.

| Events | Before | After |
|---|---|---|
| items | 125 | 126: the Orange Potion of picture 528 |
| EXP messages, and their sum | 1,073, 11,332 | the same |
| meso messages, and their sum | 165, 7,196 | the same |

None is lost. The whole engine over `gameplay-2026-12-03` gives the same: 52 items before, 53 after, and nothing else changed.

**As a browser would send them.** The message area of each recorded picture went through `tests/browser_like.py` and the browser's way of
reading. No reading changed. Events were added, and none lost:

| Pictures | Events added |
|---|---|
| all, about four a second | 2: a Charm of the Undead, and 9 EXP |
| two a second, as the share sends | 4: a Charm of the Undead, an Orange Potion, a Pie Flour, and 20 EXP |

Each one was looked up in the game's own pictures. All are real messages, and each is told once. They were lost before because another
item's line was taken for them, or because the stack was followed a line wrong.

## Cost

Smallest of six runs each, taken in turns, on the 396 pictures with an item line:

| | Before | After |
|---|---|---|
| reading the message area | 7.29 ms | 7.02 ms |
| following the lines | 0.0063 ms | 0.0072 ms |
| reading the two pictures with a wrong name | 6.52 ms | 6.39 ms |

The readings differ by less than one run from the next, so reading costs the same.

## Why the Pie Flour is not counted

It has another cause, so it was not changed here.

- The Pie Flour is read once, in picture 527, at strength 0.835. In 528 a bright object covers the "l" and the space beside it, and the
  line is not read. In 529 it has faded.
- Below 0.95 `Gains` believes a name only when it is read twice.
- 27 messages in the recordings are lost in this way. A text for an item is at the end.

## Records and documents

- The gaps of `helpers/gain-messages`.
- `docs/design.md` (sections 6.4 and 8.4) and a release note.
- The plan's reasons for not touching `README.md`, `docs/plugins.md` and `docs/compatibility.md` still hold.

## What the plan or spec got wrong

- **The first letter table was too short.** It compared only letters with an equally wide ink, so it missed "i" read as "j" and "l" read
  as "t". The spec was corrected before any code. Still no whole name of the tables turns into another, but eight shortened ones do, not
  two.
- **The spec said that the "l" could also be a "!".** In the font it can, but the "!" has its gap elsewhere, and the shadow there tells
  the two apart. So the test for two fitting items uses a name with two changed letters.

## Autonomous decisions

Decided by the orchestrator on 2026-12-19:

- **Option C,** the correction with the shadow as proof. It touches no name that the tables have.
- **The names rule in the same item.** Two different items picked up one after the other, with the same count, are ordinary play, and
  today they can be taken for one message. Only both changes together count the lost potion.

Decided while building:

- **When names are compared, any number of added pixels counts** for a misread letter; the limit of 3 holds only for the correction. Taking
  two readings of one message for two is worse there, and two known names are never alike.
- **The categories are compared by the same rule,** since a letter of "Equip" can be misread too.
- **The helpers get the picture's font set from the engine,** rather than each line carrying it.

## Text for a new item

Title: Gain messages: an item read only once below strength 0.95 is not counted, though its name is in the item table

> `Gains` believes an item's name below strength 0.95 only when it was read twice (`SURE` in `leafpeek/helpers/gains.py`), because
> something bright can turn one letter into another. On the 86 recordings this loses 27 of 153 item messages: each was read once, with a
> name that the tables have. Example: the Pie Flour in `gameplay-2026-12-03/000527`, at 0.835.
>
> Since 2026-12-19 the letters that light can change are known (`Font.lit_from`). With up to 3 changed pixels no whole name in the tables
> turns into another, and eight shortened ones do. So a name that the tables have could be believed at once, as names from a browser's
> pictures already are, except those eight.
>
> Tried on the recordings: 153 items instead of 126, none lost, EXP the same. Still to do: look at each of the 27 by eye, find out whether
> a count can be misread (a 3 as an 8 takes 5 pixels), and decide about two readings of one message that differ.

## Not checked

- **The Windows letters on real pictures of LeafPeek's own capture:** only drawn lines, as every recording here is from the Mac.
- **The owner's 240 kept browser pictures:** they are not on this computer, so their tests are skipped. The browser comparison used the
  recordings instead, with the Mac's letters.
- The QA plan is not posted as a comment, since this run's rules leave comments to the orchestrator.
