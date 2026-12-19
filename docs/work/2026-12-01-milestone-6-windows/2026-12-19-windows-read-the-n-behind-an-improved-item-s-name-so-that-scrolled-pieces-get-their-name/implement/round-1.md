# Implement, round 1

Branch `plus-n`, worktree `.claude/worktrees/plus-n` on the Windows computer. The change is in 09dbbb1c; the last commit with code, tests only, is 61f7df45.

## Learned

- `+ 1 2 3` and the touching pairs `+4 +6 +7`, so "(+1)", "(+2)", "(+3)", "(+4)", "(+6)" and "(+7)" read. No letter was lost and no ink changed. Only the side gaps of ")" moved: 2 and
  2 became 0 and 1.
- 18 lines of 16 different items teach them (Blue Avenger and Emerald Earrings have two N each, Blue Avenger (F) (+6) and Bazlud (+7) come from older captures). Bazlud gave the 7 its second name.
- Not learned: 0 (only Dark Avenger (F) (+10) shows it), and 5, 8 and 9 (never seen). `tasks/win-plus-n-names.yaml` asks for them.

## The tool

- `Line.improved` is set only for a committed name with "(+N)". Then the table check and the gender use the name without it. A name the table lacks is still refused, and so is a
  "(+N)" from any other source. In play an orange name is not kept as a sample.
- Beyond the spec: one item's name with two N counts as one witness, not two.

## Every own capture, before (main 0dac2106) and after

2298 pictures: the 534 of the player shops, all task results, recordings and reports, and the debug pictures. Every field of `descriptions` and `equipment_numbers` was compared.

- 542 pieces of equipment: 419 the same, 123 newly named, none changed or lost. The 123 are 17 different pieces (name and N).
- By eye, one picture of each was compared with what is read: all right.
- `descriptions` is given 126 times more (343 to 469): the 123, and 3 clean items shown beside an improved one (Scimitar, Forked Dagger, Titan). Their names read before too; the value was
  withheld because the name beside them did not read.
- Only two different improved pieces read in full, with Type and speed: Dark Pilfer (+4) and Gold Arbion (+2). The others wait for stat letters.

## N against the slots

17 different pieces checked, against the slots in the table and those left in the same description. N is at most the slots used in all 17.

## The hand over the name

A measurement outside the suite, with the final letters: 9 forms of the hand at every place over each of the 18 names, 951,192 pictures. Right 270,335, unread 680,857, another name, another N or a
clean piece 0. The suite keeps a small one: 3 names, fixed places, every form.

## Still unread in these captures

Besides "(+10)", one Blue Avenger (F) (+1) whose first letter the hand covers. White names with a hyphen, a "5" or a "q", and names longer than the box, are as before.

## Checks

- Seen failing first: the tool's four tests, the crops and the list of letters. The tests with the hand, a name cut short, and an orange name in play hold with the old letters
  too, as those read no such name.
- Related tests (45 files): 3178 passed, 216 skipped, 5 failed. All five used Gold Arbion (+2) as the name that does not read. They now cover the end of its name for that, and say what
  reads when it is in view. Their two files and the four files changed before passed after that: 239 passed, 14 skipped.
- The verdict: Gold Arbion (+2), a kept picture, gives a scrolled piece's verdict in a test (a missing price without prices, a cost with them).
- `check-rules leafpeek/`: exit 0. `tcw validate`: only the known errors about `capabilities-start.yaml`.
- Not run: the full suite, since the game is open.
