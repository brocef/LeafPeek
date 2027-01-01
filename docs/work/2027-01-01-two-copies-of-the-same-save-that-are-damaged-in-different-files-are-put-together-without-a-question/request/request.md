# Two copies of the same save that are damaged in different files are put together without a question

LeafPeek in the browser keeps two copies of a player's files. When both are of the same save and each has lost a different file, every file is still there whole in one of them. Today the player is asked all the same, and going on loses the files of the copy that is taken.

**What should change:** each lost file is taken from the other copy when both are of the very same save. Nothing of different ages is mixed then, so the player need not be asked.

**What has to be settled:** the reader needs one copy that counts as good (`newest` in `web/library/src/reader/pair.ts`). Here neither is, so both have to be repaired from a reading out of two places, and a kill of the browser in between must not make it worse. The count alone may not prove that two lists are of the same save.

## Origin

The review of the spec of leafpeek.work/2026-12-31-when-a-saved-file-is-damaged-the-question-to-the-player-names-the-older-whole-copy-too-and-that-copy-is-not, 1 January 2027. Found by reading, and not tried. That item leaves it out (its Non-goals).

## References

- `web/library/src/reader/pair.ts`, where a copy is taken or counts as behind
- leafpeek.work/2026-12-31-when-a-saved-file-is-damaged-the-question-to-the-player-names-the-older-whole-copy-too-and-that-copy-is-not, which offers a whole older copy

No blocker is known.
