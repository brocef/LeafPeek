# Implement round 2

Branch `glow-names`, worktree `.claude/worktrees/agent-a9414e591a527b8e5`. Code: commit 8490a5ab. It answers the findings in review round 1.

## What was done

1. **Crescent Polearm.** After the look in near colours, the name is looked at without the ink that lies wholly in rows 10 to 12 and touches none above. Single pixels stay at first, since a "y" has a loose one there in both letter sets, and so has the Mac's ")". Only a name of the tables is taken.
2. **Names cut short.** A name of the tables is looked at again where near-coloured pixels stand in it or just after it.
3. **What a further look refuses:** a name that ink under a stronger glow follows (up to 130 off), or after which the picture ends within 12 columns.
4. **Tests.** 26 of the 42 in `tests/test_glowing_name.py` are new. On round 1's code 20 of them fail. The test that passed without the shortcut now counts the looks. Each guard was taken out once, and a test failed each time.
5. **Words:** design.md, the capability and its gap, the request, the spec and the release note.
6. **New item:** `2026-12-25-descriptions-a-name-cut-at-a-word-by-the-picture-s-edge-or-another-window-reads-as-a-shorter-item`.

## Every stored picture against main (174e38bb)

9,133 pictures, 546 of them from a browser, each read with both letter sets. Two differ: the report of Dark Seraphim and the debug picture of the same moment, which now read. The 978 own pictures with a description were also sent as Chrome sends them from a Mac and from Windows. The same two differ. No picture lost a value.

## Drawn names

185,075 names in four runs of each kind, with random glows, a strength for each word, tips and cuts. "Browser" is a Mac's sending for the Mac's letters and Windows' for the Windows letters.

| Letters | Drawn | Newly read | Of these wrong on main | Newly wrong | Lost |
| --- | --- | --- | --- | --- | --- |
| Mac, exact | 59,457 | 11,615 | 484 | 0 | 0 |
| Mac, browser | 36,012 | 6,558 | 302 | 0 | 0 |
| Windows, exact | 54,523 | 11,324 | 27 | 0 | 0 |
| Windows, browser | 35,083 | 6,797 | 24 | 0 | 0 |

- One check that could never act was removed after that. Another 83,118 names then gave none newly wrong and none lost.
- Round 1 gave 278 wrong names here where main gave none. Now there are none.
- Round 1 read 722 names that are unread again, as on main. In 716 the picture was cut, mostly just after the name.
- **Still wrong, as on main:** 8,450 names cut by the picture's edge (the new item), and 2,104 under stronger glows. Many are texts that no table has.
- **Tails:** every name of the tables with rows of its tails taken away, about 149,000 pictures: no name became wrong that was not so on main.

## Time for a name, in ms

| | main | round 1 | now |
| --- | --- | --- | --- |
| Reads | 0.03 | 0.03 | 0.04 to 0.05 |
| Reads, from a browser | 0.03 | 0.03 | 0.10 to 0.16 |
| Under a glow | 0.03 (unread) | 0.14 | 0.15 |
| Above a tip | 0.03 (unread) | 0.15 (unread) | 0.25 |
| Above a tip, the first time | 0.13 | 0.25 | 0.58 |

## Test result

The full suite, once: 16,525 passed and 217 skipped; then the timing tests, 141 passed and 2 skipped. None failed. `tests/test_reader_in_browser.py`: 14 passed, 1 skipped (for Windows only). `check-rules` finds no forbidden names. `tcw validate` has no errors, and one warning: review round 1 has no verdict yet, which the orchestrator adds.

## What the plan or the spec got wrong

- Crescent Polearm's cause was left open and first taken for a glow. The spec is revised.
- "White connected to nothing above is no letter" does not hold for "y" and the Mac's ")". Hence the two steps.

## For QA

The QA plan says that Crescent Polearm may still not read. It should read now, on Windows.

## Not checked

- Any run on Windows, and the real picture of Crescent Polearm: only its 13 rows were copied into a test.
- A real glowing item, or one with such a tip, from a browser.
- A tip that touches the letters, or reaches above row 10, leaves the name unread, as before.
