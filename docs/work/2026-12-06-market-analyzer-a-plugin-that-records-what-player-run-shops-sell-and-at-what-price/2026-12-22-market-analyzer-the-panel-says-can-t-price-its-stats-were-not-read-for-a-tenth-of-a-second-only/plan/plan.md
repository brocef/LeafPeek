# Plan

1. `tests/test_market_checks.py`: five pictures of a scrolled piece have the line, one without the mouse has not, a clean piece never has it.
   It fails first.
2. `leafpeek/plugins/market_analyzer/main.py`: `_verdict` no longer remembers which names it said it of.
3. On the way, `store.py`: the log line about the sums reads only the last five places of the error (`limit=-5`); its words stay the same.
4. A release note, the near tests, `check-rules`, `tcw validate`, one full run.
