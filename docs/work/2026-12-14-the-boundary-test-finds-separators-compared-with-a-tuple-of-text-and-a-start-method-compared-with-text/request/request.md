The boundary test (tests/test_os_boundary.py) misses two more ways of asking "is this Windows?" outside
leafpeek/platform/. Both were found by the adversarial code reviewer in review round 1 of
leafpeek.work/2026-12-13-the-boundary-test-finds-the-system-specific-forms-it-still-misses (its finding 5), and the
orchestrator moved them here rather than widen that item.

1. A separator compared with a tuple, list or set of text constants: `os.sep in ("\\",)`, `os.linesep in ["\r\n"]`.
   `visit_Compare` today reports a separator comparison only when another side is itself a text constant.
2. The start method read back and compared with text: `multiprocessing.get_start_method() == "fork"` (and
   `multiprocessing.get_context().get_start_method()`). Only `set_start_method` and `get_context` given a method other
   than "spawn" are reported today.

Neither form is in LeafPeek's code today (the reviewer's probe, 2026-12-14). Done when: each form is a `NEW_SITES` entry
with its expected count, `os.sep in parts` (a variable) and `get_start_method() == "spawn"` are not sites, and leafpeek/
outside platform/ stays clean.
