---
verdict: accepted
judges: 2
---

# Review round 1

23 December 2026. The orchestrating session wrote this round.

## Who reviewed

| What | By | Result |
|---|---|---|
| The first build | A code reviewer that did not write it | Seven findings, all mended in round 2. The largest: files that Git does not track could be packed |
| The mends, up to fc802acc | The orchestrating session, which read every changed line of `tools/build_reader.py` | Sound |
| The whole change | Codex (gpt-6-astra, read-only) | One finding taken: a link in the place of a tracked file was followed. Mended in 1274d5fc, with two tests seen failing without it |
| The whole change, in three pieces | The local model (gemma4) | Nothing that holds |

**Not taken from Codex:** a hand-made list for `--tracked` is trusted on purpose. Two builds of different versions at once, and a damaged version that is away for a moment while it is made anew, harm nobody:
the folder is `build/reader`, and only a developer's own page is given out from it. `compare_reader.py` stops when a set shows nothing, as criterion 8 asks, and the test with the made picture names each reader.

**Not taken from the local model:** the pattern for left-over folders is right (tests hold it), and a comparison that ends with an error does not count as equal.

## Runs of the tests

| Where | What | Result |
|---|---|---|
| Mac, fc802acc | the full run | 12,372 passed, 156 skipped; timing 141 passed, 2 skipped |
| Windows, fc802acc | the full run | 12,032 passed, 480 skipped; timing 139 passed, 5 skipped, once the PC was quiet |
| Both, 1274d5fc | the two test files of this change | 42 passed, none skipped |

The version is `0.1.0-99e8c1a0afa3` on both computers. The owner approved the four packages.
