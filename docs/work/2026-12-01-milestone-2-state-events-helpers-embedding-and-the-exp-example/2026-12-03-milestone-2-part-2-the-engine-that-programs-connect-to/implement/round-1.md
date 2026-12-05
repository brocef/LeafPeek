# Implement round 1: the engine that programs connect to

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **Subscriptions:** `leafpeek/engine/subscriptions.py`, and the `frequent` mark.
2. **Inputs:** `leafpeek/engine/inputs.py`. They are tested through the engine, in `tests/test_engine.py`, not in a file of their own.
3. **The engine:** `leafpeek/engine/loop.py`, and `leafpeek.Engine`, `LocalCapture` and `Replay`.
4. **The commands:** `leafpeek read` and `leafpeek events` share `leafpeek/tools/following.py`, which uses the engine's inputs. `events` also uses the engine;
   `read` shows single frames, so it needs only the pictures.
5. **Documents and records:** README, `examples/changes.py`, design sections 7, 12.2 and 15, and the two capabilities.

## Acceptance criteria

1 to 8. **Met:** `tests/test_subscriptions.py` and `tests/test_engine.py`.
9. **Met:** on `m0-smoke-2026-12-01` both commands print exactly what they did before, and both work on the running game.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 218 passed, 4 skipped. `check-rules` and `tcw validate` are clean. Twelve behaviours were broken on purpose, one at a time, and all were
noticed. `examples/changes.py` printed EXP and HP from the running game.

## What the plan or spec got wrong

- **Only one program at a time can take pictures of the game on a Mac.** A second one makes captures in both time out until it stops. The QA plan expected
  two programs to work; a new QA plan replaces it. The engine now explains missing pictures with a `problem` event, the README says so, and
  a work item covers the limit. Two engines in one program work.

## Records changed

`apps/embed` Partial; `state/events` stays Partial. This matches `capabilities.yaml`. The project declares no documentation entries.
