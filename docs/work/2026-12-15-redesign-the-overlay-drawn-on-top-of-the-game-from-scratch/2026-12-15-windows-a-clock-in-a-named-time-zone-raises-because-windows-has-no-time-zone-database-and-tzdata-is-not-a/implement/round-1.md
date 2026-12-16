# Implement round 1

Done by the Windows session on branch `win-tzdata` (7a86db8, off 1044de2), as the plan says. `tzdata` is unpinned: it is data
only, with no code near the game. Windows suite: 1 failed (the old width test, fixed by the width item), 3696 passed, 297
skipped in 766 s; every `test_clocks` case and the new test pass.
