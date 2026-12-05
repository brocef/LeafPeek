---
verdict: rejected
judges: 1
---

# Review round 1: plugins

**Who reviewed:** a read-only agent that did not write the code, at 929eaee. It ran the four plugin test files (30 passed, 3 skipped).

Criterion 2 was **not met**: a bad `command` in one plugin.yaml could end LeafPeek, and a plugin that sends drawings without pausing slowed the core. Criterion 3 was **not met**: deaths in a pause, a full disk,
gains just before End, minimised time and a second copy could each give a wrong or lost session. Smaller: a problem notice that stayed, no low limit on buttons, and the rules missing from docs/plugins.md.

All ten findings were checked against the code, and all were accepted. No way for a plugin to reach the game through LeafPeek was found.
