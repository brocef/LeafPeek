# Review round 1 of part D, after `implement/round-2-part-d.md` (25 December 2026)

**The verdict is still open.** The orchestrator decides it, and puts it at the top of this file with `judges: 1`. Two reviewers who did not write the code read 67df4e5d and found the code right. This lists their findings as the orchestrator passed them on, and what
`implement/round-3-part-d.md` did with each. It was written by the agent that made the changes, so it is no review of them.

| # | Finding | Checked | What was done |
|---|---|---|---|
| 1 | The setting's description and the README say that LeafPeek never reads more than the chosen number | Right | A few words in each, and in the note on `FrameInput.set_rate`. The guides, the design and the capabilities said it already. The texts under `web/` are about pictures that a browser takes, where nothing changed |
| 2 | Without `self._at_channels = False` after an error, all tests pass | Right: a brief failure of the capture after the error then hurried again | A test, which fails without that line |
| 3 | The release note promises only the gain | Right | It also says that channels 3 to 6 gain nothing, that the computer has more to do meanwhile, and what stays so in a browser |
| 4 | Channels 11 to 14 could be read under the box: 409 to 434 of the ring's 602 pixels are free, the right cell has 1.0 of them and the next 0.22 at most | Narrowed: 409 to 426 are free. A real ring moved there had 0.951 or more of them, and the next cell 0.261 at most | Built, with a shorter time limit than for the other channels |
| 5 | A player who idles on this screen is hurried without a time limit | As the orchestrator decided | Left as it is |
| 6 | The end of the hurry when LeafPeek stops | As the orchestrator decided | Left as it is |
