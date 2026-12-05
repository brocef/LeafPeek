---
verdict: rejected
judges: 1
---

# Review round 1: cut recordings into key moments

**Who reviewed:** a separate read-only agent that did not write the code. The findings were checked against the code.

## Acceptance criteria

1 to 4 are met, but recorded data could be lost in two ways that nothing showed.

## Findings

1. **Accepted, fix now.** `describe` on a recording that is still being written loses everything recorded afterwards.
2. **Accepted, fix now.** An interrupted `cut` leaves a part that looks finished but lacks labels; a missing picture leaves a broken folder.
3. **Accepted, documented.** Editing a picture in place changes it in the original and in the part. No code does this.
4. **Accepted, fix now.** A part could be made inside the recording it is cut from.
5. **Accepted, fix now.** The listed sizes overstated what deleting frees.
6. **Accepted as a limit.** `samples.jsonl` (which guided step a sampled picture came from) is not copied to a part. Only `recording info` reads it.

## What implement must do

Findings 1, 2, 4 and 5, each with a test, and a sentence in `docs/recordings.md` for 3.
