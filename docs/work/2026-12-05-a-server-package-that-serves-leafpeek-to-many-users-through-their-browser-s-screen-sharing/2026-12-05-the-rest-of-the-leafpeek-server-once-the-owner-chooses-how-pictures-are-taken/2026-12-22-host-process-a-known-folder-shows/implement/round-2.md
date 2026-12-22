# Round 2

Branch `hide-forms`, worktree `.claude/worktrees/hide-forms`. Answers `review/round-1.md`, findings 1 to 4. Merging is left to whoever moves the item on.

## What was done

1. **A code right after a folder** (finding 1). A decoded copy now decides itself where a folder begins and ends. Before, the text itself overruled it.
   `/data/accounts/17%30` and `17%2Eold` stay other folders. `17.%20Now`, which the reviewer's way would have missed, is found too.
2. **Windows names that begin like a code** (finding 2). Codes of one letter (`\n`) are no longer decoded, instead of searching one more copy. The
   pattern for plain text already knows them before a folder.
3. **A folder with `&`, `+`, `#`, `;` or `=` in its name** (finding 3). The copy of an address is searched as it is, and once more with these signs as
   spaces, if there are any. The first of these is the same copy that finding 1 needs.
4. **An `input`'s `value`** (finding 4): said in `docs/plugins.md`.
5. **LeafPeek's own lines.** A folder cut at a code left the rest of the path in view (`<folder>%20b/secret/x`), which was hidden before. One more way
   to begin a path in step 2 shortens it: `<folder>…/x`.

The new tests were seen failing first (52 cases, and one more for a code three deep), except the texts that must stay as they are.

## Existing expectations that changed

- `\u300c/data/accounts/17%20b/x` was expected to stay. It becomes `\u300c<folder>%20b/x`, as the review says. That case was taken out, and the same form without `/x` is among the
  texts that are found.
- `'/Users/op%20b/secret/x'` in LeafPeek's own lines was `'…/x'` and is `'~…/x'`. **The review did not expect this one.** It is the form of finding 1:
  `op%20b` can be `op` and a word. It has a test of its own.

## Compared with the version before

260,000 made-up texts with a known folder, in up to three codes, and as many without one:

- Nothing hidden before shows, in a plugin's lines or in LeafPeek's own. 6,999 texts that showed a folder no longer do.
- No text without a folder changes in a plugin's lines. In LeafPeek's own, 1,093 come out shorter: in made-up mixes with `~` or `<folder>` right before a code and a
  slash later (`~%22/opt/x/y`, `~%22HP/MP`). This is point 5, which cannot tell a `~` in the text from one that step 1 wrote.

**Misses left** in 200,000 of these texts, those not counted where a letter stands before the folder or its name goes on: 8,973.

| Kind | Texts |
| --- | --- |
| `#top` right after a folder, which looks like its name | 3,757 |
| `+` for a space, with plain slashes or encoded again | 3,134 |
| A Windows folder quoted three times or more | 1,609 |
| `.&v=2` right after a folder, which looks like its name | 473 |

One more was found by hand: a Windows folder with a part like a code of several letters (`\\x64`, `\\017`), right after a sign in code, in a plugin's text.
It would take one more copy or a pattern for each folder. All are in the spec, and in `docs/displays.md`.

## Time

Processor time, the slowest of 235 pieces and mixes of hostile pieces, the best of three runs each, on this Mac:

| Read | Before | After |
| --- | --- | --- |
| 2,000 letters | 4.4 ms | 4.4 ms |
| 40,000 letters | 88 to 90 ms | 90 ms |
| A panel of 40 texts of 500 letters | 42 ms | 42 ms |

7 pieces were added to the timing test. No limit changed.

## Tests

- The seven test files named for this round, with `-n 2`: 1,197 passed, none failed. Their timing tests in one process: 95 passed, none failed.
- `check-rules leafpeek/` exits 0; `tcw validate` finds nothing.
- Not run: the full suite, and Windows.

## What the plan or spec got wrong

- The spec let the text itself decide where a folder in plain letters ends. That was finding 1.
- It asked for codes such as `\n` to be decoded in the copy. That was finding 2, and it was not needed.
- Its list of what stays uncovered was too short.

## Records

No capability or term changes in this round: `leafpeek.capabilities/host/process` still says what is true.
