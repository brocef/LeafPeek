# Third draft: NOT DONE, with three MUST points (1, 2, 3), each mended by a sentence or a type.

Read: request, third draft, game.ts, examples.ts, the three reviews, the measurements; code: web/plugin-kit/src/values.ts, rust/engine/src/state.rs and subscriptions.rs, web/library/src/share/share.ts, and which plugins use which fields. Nothing compiled or run.

## MUST

**1. "Surely nothing" cannot be said.**
- game.ts:56 `pointed_at: Known<Pointed>` and :58 `dragged: Known<{…}>`. Mouse on nothing, nothing dragged: only `missing` is left, and no `WhyMissing` word fits. A program cannot tell "points at nothing" from "not known".
- game.ts:271 `sure()` gives null for "not sure" and also for a slot that is surely empty (:128, `Known<Item | null>`). `if (!sure(count))` takes a sure 0 for unknown.
- Mend: `Known<Pointed | null>`, `Known<{…} | null>`; `sure()` gives `undefined` when not sure. Done later, it is a type change under every plugin.

**2. `total` and `slot` events do not say whether the game changed or only what LeafPeek knows (game.ts:228-229).**
- s1 is one of 52, count 5. Pointed at: total of A goes 0 to 5. A gain?
- s1 = A5, named. The stack is dragged to empty s7. s1 shows another picture, so the name goes (section 5, row 1); s7 has no name. Total of A goes 5 to 0, and examples.ts:42 counts 5 potions used. The draft does not say whether a name follows a stack that moved in sight.
- A tab in parts: the player scrolls, and `likely` moves with nothing changed in the game. Parts overlap, so `likely` cannot be filled without counting twice or too little.
- Which of the three numbers `before` and `after` are is not said.
- Mend, in game.ts: "An event is told only when a count or a picture changed in the game. A name learned, lost or doubted changes `game` without an event. `before` and `after` are `likely`. No `total` events while a tab is in parts." Plus one line on a moved stack's name.

**3. Section 1 "Nothing else changes the state" and section 7 "None" against section 3 "as long as the browser says that it is live".**
- `pictures.state` and `pictures_stopped` come from no snapshot. That is a second input to `apply`, and it is not named.
- `Core` (game.ts:258-264) gives an application with its own pictures no way to say "nothing new", "paused" or "lost". So `pictures.state` cannot be filled there: either each quiet stretch over N makes names "was", or a source that stopped stays "arriving" and values stay "sure".
- Section 6, line 1 ("the same picture again confirms nothing and ends nothing") does not say whether it counts as a look for N.
- Mend: `apply(state, what came, time)`, where what came is a snapshot or a word about the pictures; the same word in `Core`; one sentence that an equal picture carries "seen until" forward and is no second look.

## LATER

**4. Question 3: too little is sure, and it is only half said.** The rules are right (honest), but the owner should know before deciding that nearly every scroll name will carry the "was" sign:
- Said: after a closed tab (section 9) and a tab not seen whole (section 10).
- Not said: a description held open for more than 2 seconds covers neighbours, whose names turn "was" until pointed at again (row 4). So several named scrolls side by side are seldom sure together.
- Not said: measurement 5 has 18 % of gaps between a browser's pictures over 2 seconds, in shops, where the game always moves. If those were not stillness, N = 2 ends names constantly.
- Not said: how a tab's length is ever learned (section 4 only says when it is forgotten), and that it is forgotten at each login. A player with an enlarged tab must scroll it through each session.

**5. No false "sure" found in sections 3 to 5** beyond weak point 1. Checked: row 2's way back, the unseen part, equal stacks, a look kept apart. An exchange needs both places in sight, so looks see it. Wording to tighten:
- Row 2, "within N seconds": of what? Write "if its whole time unread was under N".
- "No rule makes it sure but row 2": row 1 does too, when the old picture is back at the second look.
- "Goes only when another picture stands there": also at a new stint, and for a look kept apart when the list leaves sight.
- "One limit", and then three numbers (1.25, 10, 2).

**6. The order.** Line 1 cannot end names by time before line 5 says whether this look reads the place. Line 4 (which opening) needs line 5's page for "a page certain to be the same with no row in common". "A picture between two looks is applied to a copy": does an update go out, and is `on_screen` of that picture?

**7. Unanswered from the reviews.**
- Interface 2: still no table of where each of today's values and events goes. No place found for: `character_info` (market_analyzer/plugin.waiting.yaml), `gender` (market_analyzer/groups.ts, checks.ts, store), `attack_speed` (debugger/items.ts), `text_in_view` (hovers.ts); events `revived`, `item_not_in_table`, `whereabouts_changed`, `problem`.
- Interface 3: `on_screen` is "in the units of a plugin's shapes". An application has no shapes; the request forbids needing a plugin's drawing. Name the unit plainly.
- Interface 7: what events an unplaced part gives (`slot: number` cannot be null in the event).
- Evidence 4: "certain with up to 4 pages" still rests on the unchecked most pages of a shop. A collection task before step 5.
- Plugins: the helper `same` across openings is absent.

**8. examples.ts gives wrong results.**
- `expAnHour`: across a pause in one stint the hours count the pause and the gains do not; `events_lost` and `watched` are ignored. The rate is too low, silently.
- `potionsUsed`: asks whether a shop is open now, not during the event's span (`not_before` to `seen_at`). Potions sold, shop closed, inventory opened: counted as used. It also counts every item, dropped ones too.
- `prices`: sends sold rows, rows "being checked" and likely rows; `shown()` is "not for a decision". Rows of a likely page can repeat, which `Listing` does not warn of.
- `scrolls`: stacks never named are in no total, so absence reads as 0.

**9. Fields.** `Slot.count` for an empty slot and for a piece of equipment: say 0 and 1. `PlayerRow.sold`, `bundles: 0` and `look: "sold"` can disagree. `value` events carry untyped `Json`. `row` events do not say whether the row number is before or after rows moved up. `Pointed.could_be` has no tab.

**10. Question 5: step 1 is possible only in part.** The core cannot fill from today's values without remembering:
- `Opening.number` and `seen_at`; `closed` (the reader gives "not found", which section 2 says is not "closed"). So `potionsUsed` gives 0 for ever.
- `pointed_at.place`, `why_no_place`, `could_be` and `PlayerRow.piece` for shops: that logic is in rust/market/src/under_mouse.rs and hovers.rs, not in the core.
- `slot`, `total` and `row` events, `not_before`, `watched`, `cause`; `Listing.length` and rows of an NPC's shop (no reader gives its bar).
- So "plugins wait for nothing" holds for writing against made sequences, not for running: the Tracker waits for step 4, the Market Analyzer for step 5. Say that.

**11. Question 6: more than needed.** `one_of` with 52 items in each slot (389 KB measured): a group's name would do. HP and MP as events share one queue with `gained`, so a fight can cause `events_lost`. `row_is: "unknown"` beside `row: null`. `Listing.page` for an NPC's lists. The sum over all pixels (section 2) has no measured cost.

## Not checked

Whether Chrome tells a still window from one it stopped sending; the most pages of a shop; whether the game sorts.

NOT DONE. MUST: 1, 2, 3.
