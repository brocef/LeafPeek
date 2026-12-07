# Implement, round 2

Fixes for review round 1:

- **A.** A failing constructor now removes the folder it made. `FileExistsError` is told apart: then the folder
  was made by something else after the name was checked, and it is left alone. Test:
  `test_a_capture_whose_header_cannot_be_written_leaves_nothing`.
- **B.** The write thread now changes the message only if it is still the very message its own click set
  (`self.captured is asked`), not one with the same text. Test:
  `test_a_failed_capture_does_not_speak_for_a_later_one_that_took_its_name`, which orders the race: the failed
  folder is removed, a second click takes the name, and the first reports while the second is being written.

Both tests were run against the round-1 code and fail there; they pass now. `tests/test_clips.py` and
`tests/test_host.py`: 53 passed.
