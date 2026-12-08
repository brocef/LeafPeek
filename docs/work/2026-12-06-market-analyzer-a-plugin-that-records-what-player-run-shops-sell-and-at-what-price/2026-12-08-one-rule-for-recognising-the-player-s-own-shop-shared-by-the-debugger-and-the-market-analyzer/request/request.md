# One rule for recognising the player's own shop, shared by the Debugger and the Market Analyzer

Filed by the orchestrator on 2026-12-08 from the Debugger settings spec review.

The rule that recognises the player's own shop (fold every capital I to a lowercase l, then compare the seller with the
character's name) exists twice: in leafpeek/plugins/debugger/main.py (~line 76) and in the Market Analyzer's `own()`
(visits.py). If one copy changes and the other does not, the Debugger's check stops testing what the Market Analyzer
does. Put the rule in one place both plugins use (for example a small helper in the plugin library or with the status
bar's FoldedName reader), with one test.
