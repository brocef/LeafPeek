# The browser reads 4 pictures a second as the usual number

The page reads 2 a second until the player chooses, and at most 5. In a recording of busy hunting, 604 EXP messages were found at 4 a second and 590 at 2. At login, channels 3 to 6 and 11 to 14 stay unknown at 2.

**Wanted:** 4 as the usual number. A player's own choice stays, and 5 stays the most.

**Places:** `web/library/src/reader/pace.ts:17`; `rust/host/src/driven/mod.rs:16`; `rust/engine/src/inputs.rs:20`; the setting's text in `rust/host/src/settings/declare.rs:53`; the test at `rust/host/src/in_browser.rs:350`; `docs/compatibility.md:297`. The share kit is not touched: it asks for 10 already.

**Trial:** the real game, 10 minutes of hunting at 2 and 10 at 4, with the page hidden behind the game all the time. Passed when each full minute in the page's log has at least 3.8 looks a second (a proposal, not a measured limit), no minute's line is missing without a known cause, and the player sees no more stutter than at 2.

**Known:** the owner's session of 29 December kept 5.00 a second for over an hour, but 11 minute lines were missing with no known cause.

**Not in it:** more than 5 a second. That needs pictures between two looks, which the browser's reader does not have.

## Origin

Split off from `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer` after its review: it does nothing for the overlay, and the release should not wait for it.
