# Implement round 1

Branch `test-fixes`, from main 44868084.

- Searched `tests/` (`.jpg`, `.jpeg`, "jpeg", "screenshot") and the tracked files. The only JPEG is the blank picture that
  `tests/test_host.py` makes to check that a JPEG is refused; the other hits are the screenshot limit's settings and tests.
- `docs/design.md`:
  - Section 14.1: the bullet now forbids the game's JPEG screenshots in tests, with the reason.
  - Section 10: "never used to build templates or in tests (section 14.1)".
  - Section 19: a dated paragraph, "The JPEG item (2026-12-18)".
- AGENTS.md and CONTRIBUTING.md are unchanged; they already said this.

## Test result

Documents only. The full suite ran on the branch's last code commit (see the other two items' rounds). `tcw validate`: 0
errors, 0 warnings.

## Records changed

None.
