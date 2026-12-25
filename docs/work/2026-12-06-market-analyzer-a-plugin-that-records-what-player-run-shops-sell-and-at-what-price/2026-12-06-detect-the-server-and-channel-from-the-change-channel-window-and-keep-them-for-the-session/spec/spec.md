# Spec: the world and the channel, read before the game and kept

Work item: `leafpeek.work/2026-12-06-market-analyzer-…/2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`.
Written 2026-12-25 at the spec stage. Assumptions are marked **(assumption)**.

It builds on `2026-12-25-hide-the-overlay-while-the-launcher-…` ("the first item"), which finds the book on which these screens are drawn. In LeafPeek the world is called `server`, as the Market Analyzer already does.

## In short

- **The world and the channel can be read surely** on "Select a world/channel": in three recordings the right channel stood out every time.
- **`server` is offered at once.** It can only change through that screen.
- **`channel` waits for a recording.** A player can change channel in the game, and nobody has recorded what that looks like. Offered now, it would be wrong after each such change, and a wrong channel is worse than none. Until then the channel chosen at login is only written to the log.
- **The game's own change-channel window** stays open work, for the same recording.

## Capability changes

- **New: `leafpeek.capabilities/reading/world-and-channel`.** As a player, LeafPeek knows the world I chose, and later the channel, without my typing it.
- **Changed: `leafpeek.capabilities/state/values`.** Two values are kept while they are out of sight, also when the character changes.
- **Changed: `leafpeek.capabilities/state/events`.** A new event, `whereabouts_changed`.
- **Changed: `leafpeek.capabilities/plugins/market-analyzer`.** Shops are told apart by world too (part C).
- **New term: `leafpeek.taxonomy/game-state/whereabouts`.** The world and the channel the character is on, as chosen on the game's own screens.

## Problem

- The Market Analyzer writes `server` and `channel` with each visit, and both are always unknown. It takes them from the state's values (`leafpeek/plugins/market_analyzer/main.py:383`), and no reader gives them.
- A value read before the game would be lost as things are: `GameState._start` forgets every value when another character is noticed (`leafpeek/engine/state.py:213`).

## Goals

1. Read the world's name and the ringed channel on "Select a world/channel".
2. Know which channel the player entered with, or say nothing.
3. Keep both through play, map changes and a change of character, and drop them when they may be wrong.
4. Offer them to plugins, displays and programs.

## Non-goals

- Reading the channels' load bars, or how full a channel is.
- Finding the channel in any way but from the screen (design section 2).
- Worlds whose name was never seen. They give no `server`.
- Asking the player for anything on the login screens.

## What was measured

At 1366 × 768 on the Mac, on the three recordings that the first item names: 12-25, 12-16 and 12-02 (the last with an older, blurred capture).

### The screens

| What | Where (x, y, width, height) | Its own | Closest other |
|---|---|---|---|
| the sign: login, world/channel, character | 176, 96, 182, 62 | 1.0 (blurred: 0.987 or more) | 0.709 |
| the world's name: Windia, Zenith | 478, 358, 72, 30 | 1.0 (blurred: 0.987) | 0.636 |
| the box "Connecting to server" | 596, 330, 130, 24 | 1.0 (blurred: 0.981) | 0.361 |

- The numbers are correlations, as in the first item. Between December 16 and 25 the pieces are equal to the last bit.
- **The sign lags.** The bridge with the characters is there one picture before the sign changes to "Select a character" (107 and 108).
- While the scroll rolls up between two worlds, no name is there (68 to 72 and 85 to 89).

### The grid

Eight channels a row, 68 pixels apart, rows 32 apart, the first at (424, 408). Zenith's ten lie on the same grid. Each label "CH.n" is the same in every picture where nothing lies over it: 38 to 40 of 40, and 30 with the box. Two labels can be alike (26 and 28: 0.974), so one label alone proves nothing, but several in their places do.

### The ring

The ring is one drawing at the same place around each cell. 538 of its red pixels are common to channels 27, 28 and 35.

| | Share of them that is red |
|---|---|
| the ringed cell, 12 pictures, with the hand over it | 0.95 to 1.0 |
| the ringed cell, blurred | 0.894 |
| the next best cell | 0.154 at most |
| any cell in a picture without a ring | 0.084 at most |

In pictures made like Chrome's (`tests/chrome_like.py`, at 1× and 2×) the ringed cell has 0.983 or more, the next 0.147. Real ones of this screen from a browser do not exist yet.

### The three logins

| Recording | Channel | Pictures with the ring | Of them with the box | Then |
|---|---|---|---|---|
| 12-25 | 35, then 27 | 4, then 6 | the last | characters in the next picture |
| 12-16 | 28 | 2 (double click) | the first | characters in the next picture |
| 12-02 | 36 | **1** (double click) | that one | characters in the next picture |

- **A double click can leave the ring in a single picture**, at 4 pictures a second. A rule that always asks for two would miss it.
- From a picture without the ring to one with the characters it took 0.49 seconds in the quickest case.
- **The box covers channels 3 to 6 wholly, and 11 to 14 in part.**

## Design

### 1. Reading one picture

Only when the book was found, in a whole picture at the size the first item knows. What is asked, in order: the sign; then, on the world and channel screen, the name, the box, the labels and the ring.

- **Sign, name, box:** the best match at 0.9 or more, and at least 0.15 above the next.
- **The grid is proven** by at least four labels at 0.97 or more, each in its own place. Without it no ring is read, so a changed layout gives nothing.
- **The ring's channel:** a cell with at least 0.85 of the ring's pixels, while no other has more than 0.4. The channel must exist: a label stands in its cell, or in a later one.
- **No ring** is said only when the box is not there and every cell has less than 0.2. Anything between is "cannot tell".
- **From a browser** the same rules hold. The marks, the name and the ring passed in made-up pictures; `docs/compatibility.md` says "Untested" until a real share was seen.

### 2. Which channel counts

**The channel ringed last before the characters appear.** It is a candidate until then, and becomes the channel with the first picture whose sign says "Select a character". It counts when both hold:

1. **It was seen surely**, in one of two ways:
   - in one picture together with the box. The box shows that the choice was made and the game is connecting, so ring and box are two signs of one thing;
   - in two new pictures in a row, without the box.
2. **Nothing can have changed since.** After a ring with the box, the characters must come within 1.25 seconds of the last picture that showed the ring, the box or both. After rings without a box, within 0.35 seconds. The player could otherwise have clicked another channel in between. "The characters come" means the first picture of the book without the scroll, which is one before the sign changes.

**What drops the candidate:** another channel's ring (which begins anew), a picture surely without a ring, another world's name, a scroll without a name, or the login's sign.

| Case | Result |
|---|---|
| the hand over the ring | read all the same: at least 0.95 was left in all pictures |
| the box over the ring (3 to 6, sometimes 11 to 14) | the ring seen in two pictures before the box counts, as the box allows no other click **(assumption)**; with a double click it is unknown |
| the connection fails, and the grid comes back | goes on as before |
| at 1 or 2 pictures a second, such as from a browser | known when a picture catches ring and box together; else mostly unknown |

**Tried on the three recordings** with a script that is not kept:

| Pictures used | 12-25 | 12-16 | 12-02 |
|---|---|---|---|
| all (4 a second) | Windia 27 | Windia 28 | Windia, no channel: the blurred labels do not prove the grid |
| every second, both ways to begin | 27 once, none once | 28 once, none once | none |
| every fourth, all four ways to begin | 27 once, else none | 28 once, else none | none |

No other channel was ever given. So at 2 pictures a second, a browser's usual pace, about half of the logins give a channel.

The second picture that confirms a value is thus the characters' screen itself: it shows that the choice went through.

### 3. The world

`server` is the name on the scroll in the same pictures as the ring. It needs no ring of its own: with an unknown channel the world still counts, if the last two pictures of the grid showed it. It is `"Windia"` or `"Zenith"`. A name that LeafPeek does not know gives None, and one line in the log that a new world was seen.

### 4. How long they are kept

They are kept apart from the other values, in a small part of the engine of their own, so that neither a change of character nor an identity check (design 7.4) touches them.

| What happens | `server` | `channel` |
|---|---|---|
| play, map changes, a covered screen, a minimized window | kept | kept |
| another character is noticed | kept | kept |
| the login's sign, or the world and channel screen | unknown at once | unknown at once |
| the characters' screen, not reached from the channel screen in sight | unknown | unknown |
| the window is gone, or another one | unknown | unknown |
| no pictures for more than 1.25 s, but for a minimized window | kept for 5 s, then unknown | unknown |
| a change of channel in the game | kept | **not known yet how it looks** |
| LeafPeek starts after the game | unknown | unknown |

The 5 seconds: going back and choosing another world takes longer. From the login's first picture to the game it took 8.5 seconds at the quickest.

### 5. Why `channel` waits

After entering, the channel can change without any screen before play. All that is known is how a **map** change looks: one or two wholly black pictures at 4 a second. A change of channel may look the same, or not be black at all, and at 2 pictures a second even a map change's black can be missed.

- Dropping the channel at each black picture would lose it at the first portal, so it would be of no use.
- Keeping it would be wrong after each change of channel.

So `tasks/change-channel.yaml` asks for one recording: opening the window, changing the channel, arriving. Part B of the plan then settles two things from it:

1. **What ends the channel's validity**: the change-channel window having been open, a new channel chosen in it, or the arrival.
2. **Whether the window itself gives the channel**, which the request of 2026-12-06 asks for.

Until then the log says once for each entry: `world Windia, channel 27 chosen at login`. That is always true, and lets the owner check the reading.

### 6. How they are offered

- **`state.values`** holds `server`, and later `channel`, with the time they were read and `visible` False during play. Unknown means absent, as for every value.
- **A new event, `whereabouts_changed`**, carries `server` and `channel`, None where unknown. `value_changed` is not used: it never says that a value was lost, and helpers go by that.
- **The view's `values`** gets both, for displays.
- **The Market Analyzer** takes only values that are `visible` today (`main.py:118`), so part A changes nothing for it.

### 7. The Market Analyzer (part C)

It must not simply take the world once it is there:

- **All visits so far have none.** Its store looks for a shop's earlier visits with `server is ?`, so a known world would not find them, nor a visit from a day on which LeafPeek was started after the game. Noticed sales and remembered shops would break off.
- **Decided:** an unknown world matches the seller's visits of one known world, and the other way round. Only two known, different worlds make two shops. When a seller has visits in two worlds, an unknown one matches neither.
- `prices._newest_by_shop` (`prices.py:112`) and the two beside it go by the seller alone. They get the same key.
- A visit takes the world when it begins and keeps it. Learning it during a visit fills it in and does not end the visit (`visits.py:340` ends it today).

### 8. What of the request of 2026-12-06 stays open

| Wanted | Where |
|---|---|
| the core reads the world and the channel | part A, from the screen before play |
| they are kept for the session and offered to all | part A for the world, B for the channel |
| they are read from the game's change-channel window | part B, waits for the recording |
| the player is asked to open it | part B: one quiet line in the Market Analyzer's panel while a shop is open and the channel is unknown; never a box over the game |

## Acceptance criteria

Part A:

1. Replaying `login-channel-2026-12-25` gives one `whereabouts_changed` with a world: Windia, with channel 27 inside the engine and in the log. Zenith and 35 are never given.
2. `auto-new-level-digit-20261216-130102` gives Windia and 28.
3. `game-restart` gives Windia and 36, or nothing, but no other answer.
4. With every second picture of these three left out, and with only every fourth kept, each start of the count tried: the right channel or none.
5. Made-up pictures of the grid give each of the 40 channels its own number, exact and `chrome_like`, with the hand's picture over the ring's right side.
6. Made-up pictures and a clock that the test moves give each row of the tables in sections 2 and 4.
7. A sent-again picture never counts as the second one. A picture sent in parts changes nothing.
8. The state's `server` survives a change of character, and `channel` is not in the state's values.
9. On the channel screen the whole reading takes at most 5 ms at 1366 × 768 (the trial script took 2.8); in play it does not run.
10. No committed piece shows a name, an ID or a whole picture.

Part C:

11. A visit without a world and an earlier or later one with "Windia" of the same seller are one shop; "Windia" and "Zenith" are two.
12. On a store whose visits all have no world, every value of the Market Analyzer's tests stays as it is.

Part B gets its criteria when the recording is there; the spec is then revised.

## Risks

- **The world cannot change without the login screens (assumption).** The game shows no other way in these recordings.
- **The box blocks clicks on the grid (assumption).** If it did not, a channel clicked under it would show its ring in the next picture, unless the characters come first.
- **The chosen channel is the one entered (assumption).** If the game ever sends a player to another channel, for example when one is full, the ring would be wrong. Part B's window can check it.
- **The game changes the grid or adds worlds.** Then nothing is read, until its pieces are cut again.
- **Only 1366 × 768** until `tasks/before-play-2560.yaml` of the first item is recorded.
