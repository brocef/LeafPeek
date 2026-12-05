---
verdict: rejected
judges: 1
---

# Review round 1: the engine that programs connect to

**Who reviewed:** a separate read-only agent, as a quick review. The session that wrote the change reproduced all four findings with failing tests and accepts them.

Criteria 1 and 9 (its recording half) were checked by running them; the others by reading the code and tests. The reviewer did not check the running game.

## Belongs to this change

1. **Blocks:** `stop()` called inside an `on()` function raises an error, so the rest of that function does not run.
2. **Blocks:** `stop()` during a capture publishes a false `capture_paused` and marks every value as not visible.
3. A mistyped recording name looks like a finished recording. The reviewer called this separate work; it is small, so it is fixed now.
4. Starting an engine a second time gives an unclear error. The same applies.
