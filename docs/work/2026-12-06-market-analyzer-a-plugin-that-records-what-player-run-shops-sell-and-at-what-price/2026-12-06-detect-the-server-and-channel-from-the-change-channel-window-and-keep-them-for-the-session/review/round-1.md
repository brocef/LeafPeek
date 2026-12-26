# Review round 1: part A, after implement round 1 (25 December 2026)

**The verdict is still open.** The orchestrator decides it, and puts it at the top of this file with `judges: 1`. Two reviewers who did not write the code read 597bdb60. This lists their findings as the orchestrator passed them on, and what implement round 2 did with each. It was written by
the agent that made the changes, so it is no review of them.

| # | Finding | Checked | What was done |
|---|---|---|---|
| 1 | Both reviews: at the characters, "Back", another world and the characters again fit into 5 seconds without pictures, and the old world stays through play | Right: 15 of 400,000 made-up evenings gave a wrong world | From the characters until the game is seen, 1.25 seconds end the world |
| 2 | A change of character forgets the world for the rest of the evening | Right | The world stays when pictures came all the while, and the channel goes |
| 3 | "WINDIA 2" would read as Windia | Right: only 72 pixels were compared | The paper beside the name must be even |
| 4 | The tests pass with `MATCH` at 0.7, and without `AHEAD` | Right | A test for each; both changes now fail |
| 5 | `not known` in `_place` seems needless | Right | Taken out. The reader itself gives nothing at such a size, and a test says so |
| 6 | The Debugger shows only "whereabouts_changed" when the world is lost | Right | It says it in the words of `leafpeek events` |
| 7 | A wrong channel in the log after a quick refusal and another double click | Right: 6 of 400,000 evenings, before and after | A known limit in the spec's section 9, for part B |
| 8 | Pictures sent in parts count as pictures | Right | Mended: only a whole one counts, or a part that shows the status bar |
| 9 | Another client shared from a browser within 5 seconds has the same window number | Not tried again | A known limit in the spec's section 9 |
