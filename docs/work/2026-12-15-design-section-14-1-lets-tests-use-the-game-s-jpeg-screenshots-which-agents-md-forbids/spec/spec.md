# Spec: design section 14.1 forbids the game's JPEG screenshots in tests, as the rest does

## Capability changes

None. Only documents change.

## What was found

- No test uses one of the game's own JPEG screenshots. The only `.jpg` in `tests/` is in `tests/test_host.py`: a blank 10×20
  picture made with `cv2.imencode(".jpg", ...)`, which checks that the host refuses a JPEG it is sent. No `.jpg` or `.jpeg`
  file is tracked in the repository.
- Design section 14.1 allowed them "only as an extra check". Section 10 forbade them for templates, and AGENTS.md (and so
  CLAUDE.md) and CONTRIBUTING.md forbade them for templates and tests.

## Decision

Forbid them everywhere, so that section 14.1 matches the rule that agents and contributors already follow. An extra check run
only on the owner's machine was weighed and not chosen. A JPEG damages one- and two-pixel letters, so a reading on one could
be wrong because of the picture alone. Such a check would then fail without saying anything about the readers. Lossless
captures already cover every display mode.

## Criteria

1. Section 14.1 forbids them in tests, and section 10 names tests as well as templates.
2. AGENTS.md and CONTRIBUTING.md need no change: they already say this.
3. Section 19 has a dated line.
