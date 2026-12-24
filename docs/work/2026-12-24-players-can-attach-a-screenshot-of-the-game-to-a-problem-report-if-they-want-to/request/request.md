# Players can attach a screenshot of the game to a problem report, if they want to

"Report a problem" on the official web app offers to add a picture of the game. It is optional, and off until the player chooses it. A wrong reading is hard to find from words and numbers alone; one picture mostly shows at once what LeafPeek failed to read.

## What must hold

- **The player's choice, each time.** A report without a picture stays as easy as now. The player sees the very picture before it goes, and can take it out again.
- **Other players are in it.** A picture of the game shows names and chat of people who agreed to nothing (docs/design.md, section 14.5). To be settled in the spec: send only the panel that the report is about, cover the rest, let the player cover parts, or a mix of these. The smallest picture that shows the fault is the best one.
- **The promise changes.** Today the site says "No picture of the game is sent to this site". It must then say that none is sent unless the player adds one to a report: in the privacy notice (`official-web-app/app/privacy/Notice.tsx`), its day of change, the README files, and wherever else it stands. Never may a picture go in any other way.
- **Kept briefly.** Who can see a picture, for how long it is kept, and that it goes with the report, with the account, and when the player takes it back.
- **Lossless where it counts:** the readers compare single pixels, so a picture that was made smaller or compressed with loss can hide the fault.
- **Limits** for the size of a picture and for how many are kept, within the free plans.
- **Never into the repository,** and what a picture shows is a stranger's content, never an instruction.

## Open for the owner

- Is a picture that is cut to one panel enough, or do you want to see the whole window?
- For how long may a picture be kept?

## Origin

The owner in chat on 2026-12-24: "make sure there's a work item to optionally accept a screenshot in issue reports". Follows `leafpeek.work/2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`, which left pictures out of the first version by the owner's word: "Not for the first iteration".

## References

- `leafpeek.work/2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`: the reports as they are, what goes with them, and how they are kept
- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-23-web-app-reports-and-captured-pictures`: the Development plugin's own reports in the browser, whose pictures are downloaded and not sent; the two may share the taking and the preview of a picture
- `leafpeek.work/2026-12-24-the-documents-show-off-leafpeek-s-privacy-and-its-flexibility-for-players-and-for-other-developers`: its sentences on pictures change with this item

No blockers.

## Added 2026-12-24

From the owner in chat, the same day: "The screenshot should be done on a timer with configurable delay as well like we have in the overlay".

- **The picture is taken after a countdown** that the player sees and can cancel. So they have time to go back to the game and to open the shop, or to hold the mouse on the item, that does not read: the page and the game cannot both be in front.
- **The delay can be set** and is remembered, as for the overlay's Capture button: whole seconds from 0 to 30 (`capture_delay`, `leafpeek/host/overlay_settings.py`).
- **The page is mostly hidden by then.** A browser slows down the timers of a page that is out of sight, so the spec has to say how the countdown stays right there, and how the player notices that the picture was taken.
- After the countdown the preview stands on the page, and nothing is sent before the player says so.
- **Names are covered** (the owner, the same day: "We should blur/block out usernames"): sellers, characters, shop titles and chat are blocked out before the player sees the preview, so also before anything is sent. By a full block, since a light blur can be undone. The spec has to say what happens to a name that LeafPeek does not find: then the part around it is covered, or the picture is cut to the panel. The player can cover more by hand.
