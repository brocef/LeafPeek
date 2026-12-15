# test_a_slow_report_does_not_hold_the_lock can pass without the report being in progress

`tests/test_collecting.py::test_a_slow_report_does_not_hold_the_lock` starts a report without waiting (`wait=False`) and then
asks for a capture. Nothing makes it wait until the report has actually begun its slow part (its `hold_frames` fixture gives
no signal), so on a busy machine the capture can be answered before the report starts, and the test passes without testing
that a slow report leaves the lock free. It cannot fail falsely; it can only pass without meaning anything.

Asked: give `hold_frames` a "reached" signal like `held_move`'s (item
2026-12-14-the-discard-refuses-a-capture-test-can-ask-for-the-capture-before-the-discard-has-marked-its-task-and-fails) and
have the test wait for it, and check the other `wait=False` tests for the same gap.

Origin: found by the builder of that item, 2026-12-15.
