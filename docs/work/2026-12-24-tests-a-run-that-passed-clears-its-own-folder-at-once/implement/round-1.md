# Implement, round 1

- The test failed first for the runs that passed, and passes with the hook.
- `WITH_RELEASE`, which other inner tests add to conftest, has a `pytest_unconfigure` of its own that takes the place of this one. Those inner runs make no folder of their own, so nothing stays behind through it.
