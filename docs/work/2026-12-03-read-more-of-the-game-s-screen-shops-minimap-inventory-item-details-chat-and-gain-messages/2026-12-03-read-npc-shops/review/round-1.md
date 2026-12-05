---
verdict: rejected
judges: 1
---

# Review round 1: read NPC shops

**Who reviewed:** a separate read-only agent that did not write the code. The findings were checked against the code.

## Acceptance criteria

1 to 6 are met, but an item's name could be read wrongly in two ways. Neither happens in the recording.

## Findings

1. **Accepted, fix now.** A capital I inside a word was read as l ("VlP Ticket"), and a word that begins with a lowercase l was read with an I.
2. **Accepted, fix now.** A name wider than the read area was read as a shorter name.
3. **Accepted, separate change.** During an identity check the snapshot shows an old value as visible. Older engine behaviour.
4. **Accepted, fix now.** `examples/shop.py` said things the reader does not know.
5. **Accepted, separate change.** A panel of another extension with the same name replaces a built-in one. Older engine behaviour.

## What implement must do

Findings 1, 2 and 4; 1 and 2 each with a test.
