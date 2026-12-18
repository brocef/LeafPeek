# A picture sent again by the browser share never confirms a held value, so one misread is not accepted as two readings

While the game stands still, the browser share sends its last picture again about once a second. The engine reads it as a new
picture with a new time.

An unusual change (an EXP that fell, a new level) is held until a later reading agrees with it. `leafpeek/engine/state.py`
(around lines 270 to 283) does not check that the later reading comes from a new picture. A picture sent again agrees with itself
exactly, so one misread is accepted as if it had been read twice.

Wanted: only a new picture can confirm, or count against, a held value. The share must still not be taken for lost, and the
values shown must stay current as they are today.

## Points for the spec

- The rule covers every held value (level and EXP, name, job and others), not only EXP.
- Decide how a repeated picture is known. The resend item chose "read exactly alike" for gain messages, and did not carry the
  page's `again` mark to the engine. For status bar values, two real pictures of a character standing still are also read exactly
  alike, and those must still confirm. So that answer may not work here, and the mark may be needed.
- Not measured: how often a misread picture is the one sent again.

## Origin

Found on 2026-12-18 by the builder that brought
`2026-12-16-count-exp-gained-without-an-accepted-level-working-out-level-ups-and-each-level-s-need-from-the-exp-and-its` up to
main. Main already behaves this way for EXP and level. A bug. Filed without asking the owner (an autonomous run).

The builder also reports that on that item's branch, when the level is never read but the name is, one such misread can stop the
EXP count until the level is read twice. Main counts no EXP at all in that case. That item's review is checking this.

## References

- `2026-12-18-the-same-picture-sent-again-by-the-browser-share-never-counts-a-message-twice` (completed): the same cause, fixed for
  gain messages only. Its spec weighs the ways to tell a repeated picture.
- `leafpeek/engine/state.py` (`observe`, `_Held`), `leafpeek/tools/browser_share.py` (`SharedInput`, the `again` mark),
  `leafpeek/engine/inputs.py` (`PushInput`).

No blockers found.
