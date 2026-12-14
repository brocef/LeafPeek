---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** two read-only reviewers that did not write the code, the adversarial code reviewer and Codex (read-only sandbox,
confirmed from its session header), with the Mac session reading the change itself.

## Verdicts

- **Adversarial code reviewer: ACCEPT.** Nothing blocking. It checked that both entry points (`leafpeek` and `python -m
  leafpeek`) go through `main`, that no module imports NumPy before `limit_threads`, that the fixture's claim about
  `monkeypatch.delenv` is true of the installed pytest, and how the fixture's teardown orders with monkeypatch's.
  `tests/test_cli_openblas.py`: 23 passed.
- **Codex: ACCEPT.** No defect on the commands covered, the fixture's restoring (set, unset, empty, a test that raises), or the
  regressions the tests guard.

## Findings and what was done

1. The spec still said the fixture works "through `monkeypatch`". Corrected in this round's commit.
2. `test_after_main_the_setting_is_put_back` proves the fixture only when the variable is unset at the start, and is skipped when
   run alone (both reviewers). Accepted as it is: it fails without the fixture in the usual case, and says when it is skipped.
3. The every-command test mostly restates `not in UNLIMITED`; it does fail on the two regressions that matter. No change.

## Not checked here

The Windows memory measurements (criterion 10, QA plan scenarios 1-4) wait for a Windows session.

## Autonomous decisions

- Accepted on both reviewers' ACCEPT, with finding 1 fixed and 2-3 left as they are, for the reasons above.
