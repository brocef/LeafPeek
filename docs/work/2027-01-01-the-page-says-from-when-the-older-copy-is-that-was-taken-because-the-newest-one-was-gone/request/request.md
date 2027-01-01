# The page says from when the older copy is that was taken because the newest one was gone

LeafPeek in the browser keeps two copies of a player's files. When the newest copy is gone altogether, the other one is taken without a word, however old it is. That is right, since nothing else is left. But the player does not learn that hours or days are missing.

**What should change:** the page says that the newest copy was gone, and from when the one is that was taken. Nothing has to be chosen.

**How often:** in 1,800 kills of Chromium on a Mac it deleted one of the two copies 68 times (`docs/design.md`, 12.5). The other one is then mostly of the same save or one before, and nothing need be said. It matters where the other copy could not be written for a while.

**What has to be settled:** the count of the copy that is gone is not known, so LeafPeek cannot tell by it how much is missing. The time of the copy that was taken is known.

## Origin

The review of the spec of leafpeek.work/2026-12-31-when-a-saved-file-is-damaged-the-question-to-the-player-names-the-older-whole-copy-too-and-that-copy-is-not, 1 January 2027. Found by reading. That item leaves it out (its Non-goals).

## References

- `web/library/src/reader/pair.ts`, `both`, which takes the copy
- `official-web-app/app/(player)/sharing-words.ts`, the texts of the site
- leafpeek.work/2026-12-31-when-a-saved-file-is-damaged-the-question-to-the-player-names-the-older-whole-copy-too-and-that-copy-is-not, which shows the time of an older copy in a question

No blocker is known.
