# Implement, round 5

Branch `server-part-6a`, worktree `.claude/worktrees/server-part-6a`, on the owner's Mac. It answers the review of 2026-12-22 (the comment of 19:07:29Z), four findings.
`origin/main` was merged first (8b7562c5), without conflicts.

## Finding 1: a misread could confirm itself

**Every picture of the game now has a number, given by its sender.** With `--less`:

- `H` has one more key in its head, `picture`.
- `P` begins with a head too, `{"picture": n}`, and `R` is such a head alone.
- Without `--less`, `P` and `R` are as they were. A test sends both forms.

The process compares the number with that of the last picture it handed to the engine. The same one goes on as `again`.

**Why a number and not a mark "again".** The sender does not know what arrived:

- a picture that was lost or refused was never seen, and must count as new when it is sent again;
- one that was seen, and whose repeat was refused, must not.

With a mark the process would have to guess. With the number it knows.

**The open points, decided:**

| Case | What happens |
|---|---|
| a picture was lost on the way, refused, or dropped while it waited | sent again it is new, and confirms |
| a part sent again as a whole | it is `again`. Panels that the part did not hold are read and shown; a value of theirs that already waits for a second reading waits one picture longer |
| `R` after a picture sent again | repeats that one |
| letters, helpers | as for `R`: the letters stay, no message is counted again |
| one number for every picture | values are still right; one that waits is not confirmed |
| a new number for an old picture | a misread can confirm itself, for that player only |

**Found on the way, and repaired: `R` after a lost picture.** `R` said nothing about which picture it meant. When the last one was lost and the game then stood still, the process repeated the one before it, and its
old values were told as read now. An `R` with another number than the last picture taken is now refused, and a first whole is wished.

## Finding 2: the interface's size changes in a window that keeps its own

- **A strip with the right pixels that shows the normal size** refuses its `H`, forgets the scale of that window size and wishes a `P`. No warning. Sending less goes on after the `P`.
- **Other pixels, another start or another `exact`** still end it.
- **What stops an endless circle:** a second such strip at the same window size ends it, unless a `P` showed the normal size or a strip agreed in between. That is two `P`s in all.
- **An older `P`** that still waited for the engine does not bring the old scale back.
- **From normal to double** there is no strip. The status bar stays away, and a `P` is wished after 5 seconds, as before. Now tested.

## Finding 3: the guide

The three gaps are filled. Read once more as a sender's author, it also lacked: which `W` a part's places come from, that an empty `places` still means a message, that a `P` and a first whole count as wholes, that what you hold
stays what you sent when it was refused, and a `P`'s largest size. All are in it now.

## Finding 4: tests

- For each case above, and for the picture's own time in `Asking.seen`.
- `test_averaging_an_exact_double_and_halving_a_normal_size_are_noticed` expected the old verdict. It now expects the new one, with the reason in its text.
- **How they were seen failing:** the format and the code came first, so most new tests passed on their first run. Then 28 changes, each breaking one rule, were made one at a time; two put back the behaviour the review found. Five were not
  noticed. Two new tests and two more checks in an old one now notice them, and those five were broken again.

## The reviewer's script and random sessions

- **`one.py` as it was** gives each message a new number, so its pictures count as new, as they should. With the pictures sent under their old number, `first`, `whole` and `P` leave 75.53, as `R` does. After the
  change of size and two `P`s, `scale` is 2 again and not `null`.
- **Random sessions**, made-up pictures, with late, lost and damaged messages, a slow engine and 30% of the pictures sent again: 28 sessions in 90 seconds, and 23 more in which the interface's size changed often
  (20 strips showed it). No value wrong, none confirmed by its own picture, `again` right every time, the saving never ended, the right scale at the end.
- An old value that differed stayed visible for 1.5 seconds at most in these, and for 3.0 in an earlier run with `W` late by three pictures and up to 6 pictures waiting: its panel was not looked for yet.
- **Two things that looked wrong at first and were not:** a flat grey picture of 1,440 rows without a status bar passes for a doubled one as a `P`, while an `H` reads its map rightly; and in 8 of the 51 sessions an identity check
  still waited at the end, since the made-up pictures show no character's name (design 7.4).

## The owner's pictures once more

545 pictures, 16 sessions, as in round 4: **0 differences**. 9,188 values and 5,540 areas equal, all events equal, none refused. The rate is unchanged (3.57 megabits a second in the worst 120 pictures). Only numbers were kept.
The run with each `W` late was not repeated.

## Documents and records

- `docs/displays.md`, `docs/design.md` (5.5, 7.2 and the review history), and the spec (sections 2, 3, 8, 9, 10, 12, criteria 1, 4 and 7).
- No capability or taxonomy record says anything that changed. The release note stays true.

## What the spec got wrong

- It let the kit meet a wish from its last picture and gave it no way to say so.
- It took a normal size in a strip for a mistake of the kit.
- It said that the process always notices a lost picture. After an `R` it did not.

## Test results

- Parts, asking, the check strip, the host process, host, engine, state and the fixed-sleeps check, `-n 2`: **908 passed**.
- Their timing tests, in one process: **18 passed**.
- `check-rules leafpeek/` exits 0; `tcw validate`: 0 errors. Nothing under `leafpeek/platform/`, no dependency and not `AGENTS.md` changed.
- The full suite was not run. Not checked: Windows, a real browser.

## For part 6b

Its request does not name the picture's number. This item's spec, section 12, does, and counts where the two differ.
