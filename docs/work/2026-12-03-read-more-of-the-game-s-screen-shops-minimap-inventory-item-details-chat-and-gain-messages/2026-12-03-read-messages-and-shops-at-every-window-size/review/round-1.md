---
verdict: rejected
judges: 1
---

# Review round 1: read messages and shops at every window size

**Who reviewed:** a separate read-only agent that did not write the code. No wrong values were found.

## Acceptance criteria

1 to 3 are met on the recording, but the README promised more than was read.

## Findings

1. **Accepted, fixed during the review (78609a8).** Double size was missed on ordinary maps. The project owner reported it too: the recording's map is black beside the status bar.
2. **Accepted, fix now.** No messages in full screen with black bars above and below.
3. **Accepted, fix now.** Messages looked for in the wrong place when the side bars are not those of a 4:3 picture.
4. **Accepted as a limit.** Something bright in a black bar, such as the mouse pointer, moves the search for that picture.
5. **Accepted, fix now.** A black bar at the bottom of a tall picture looked like a doubled interface.

`tools/build_templates.py` does not halve pictures at double size: accepted as a limit, since templates are built from pictures at normal size.

## What implement must do

Findings 2, 3 and 5, each with a test.
