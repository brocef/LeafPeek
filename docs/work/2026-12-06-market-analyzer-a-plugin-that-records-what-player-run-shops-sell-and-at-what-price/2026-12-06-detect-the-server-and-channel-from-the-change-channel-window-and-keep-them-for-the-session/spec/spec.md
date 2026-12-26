# Spec: the world and the channel, read before the game and kept

Work item: `leafpeek.work/2026-12-06-market-analyzer-…/2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`.
Written 2026-12-25 at the spec stage, and corrected the same day after its review (`spec/review-round-1.md`). Assumptions are marked **(assumption)**. Corrected three times more while part A was built and reviewed (section 9). Part B was added the same evening, from the first recording of a change of channel (sections 10 to 16).

It builds on `2026-12-25-hide-the-overlay-while-the-launcher-…` ("the first item"), which finds the book on which these screens are drawn. In LeafPeek the world is called `server`, as the Market Analyzer already does.

## In short

- **The world and the channel can be read surely** on "Select a world/channel": in three recordings the right channel stood out every time.
- **`server` is offered at once.** It can only change through that screen.
- **`channel` is offered with part B** (sections 10 to 16). The game's change-channel window names the current channel surely. After a change the new one is known only when the click on it was seen; else it is unknown until the window is opened again. Until part B is built, the channel chosen at login is only written to the log.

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
- **The box covers the ring's place at channels 3 to 6 wholly, and at 11 to 14 in part.** At every other channel none of the ring's 538 pixels lies under it.
- **The box can go one picture before the characters come** (12-16).

## Design

### 1. Reading one picture

Only when the book was found, in a whole picture at the size the first item knows. What is asked, in order: the sign; then, on the world and channel screen, the name, the box, the labels and the ring.

- **Sign, name, box:** the best match at 0.9 or more, and at least 0.15 above the next.
- **The grid is proven** by at least four labels at 0.97 or more, each in its own place. Without it no ring is read, so a changed layout gives nothing.
- **The ring's channel:** a cell with at least 0.85 of the ring's pixels, while no other has more than 0.4. The channel must exist: a label stands in its cell, or in a later one.
- **Without a ring, cell by cell.** A cell is surely without a ring when it has less than 0.2. Under the box this is said only of the cells that the box leaves free; channels 3 to 6 are then "covered", and of 11 to 14 only the part beside the box is asked for (section 9). Anything between is "cannot tell".
- **From a browser** the same rules hold. The marks, the name and the ring passed in made-up pictures; `docs/compatibility.md` says "Untested" until a real share was seen.

### 2. Which channel counts

**The channel ringed last before the characters appear.** It is a candidate until then, and becomes the channel with the first picture whose sign says "Select a character". It counts when both hold:

1. **It was seen surely**, in one of two ways:
   - in one picture together with the box. The box shows that the choice was made and the game is connecting, so ring and box are two signs of one thing;
   - in two new pictures in a row, without the box.
2. **Nothing can have changed since.** After a ring with the box, the characters must come within 1.25 seconds of the last picture that showed the ring, the box or both; at channels 11 to 14 within 0.35 (section 9). After rings without a box, within 0.35 seconds. The player could otherwise have clicked another channel in between. **The last picture decides which limit holds:** once a picture shows the grid without the box, as after a refusal, it is 0.35 seconds again. "The characters come" means the first picture of the book without the scroll, which is one before the sign changes.

**What drops the candidate:**

- another channel's ring, which begins anew;
- a picture in which the candidate's own cell is surely without its ring, also under the box;
- the box over the candidate's own cell, at channels 3 to 6: nobody can see whether the ring is still there;
- a picture without the box in which the ring cannot be told;
- another world's name, a scroll without a name, or the login's sign.

So a ring on 27, a double click on 4 and the box over 4's ring give no channel: 27's cell is in sight, and empty.

| Case | Result |
|---|---|
| the hand over the ring | read all the same: at least 0.95 was left in all pictures |
| the box over the ring's place (3 to 6) | unknown. These four are known only when no picture catches the box |
| the box over a part of it (11 to 14) | known, when the characters come within 0.35 seconds |
| the connection is refused, and the grid comes back | the candidate stays while its ring is in sight, with 0.35 seconds from its last picture |
| after a refusal another channel is clicked | that one's ring begins anew, and needs the box or two pictures of its own |
| at 1 or 2 pictures a second, such as from a browser | known when a picture catches ring and box together; else mostly unknown |

**Tried on the three recordings** with a script that is not kept, and again with the rules as corrected after the review. The results are the same:

| Pictures used | 12-25 | 12-16 | 12-02 |
|---|---|---|---|
| all (4 a second) | Windia 27 | Windia 28 | no channel: the blurred labels do not prove the grid |
| every second, both ways to begin | 27 once, none once | 28 once, none once | none |
| every fourth, all four ways to begin | 27 once, else none | 28 once, else none | none |

No other channel was ever given. Seven made-up runs gave what the rules say, among them 27 with a double click on 4, a refusal with late characters, and a refusal with another channel after it. So at 2 pictures a second, a browser's usual pace, about half of the logins give a channel.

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
| the characters' screen after play, with pictures all the while (a change of character) | kept | unknown |
| the characters' screen after play, with more than 1.25 s without a picture on the way | unknown | unknown |
| the window is gone, or another one | unknown | unknown |
| pictures of a size whose places are not known (first item, section 1), for 1.25 s or less | kept | kept |
| the same for longer | unknown | unknown |
| in play, no pictures for more than 1.25 s, but for a minimized window | kept until 5 s after the last picture of the game, then unknown | unknown |
| from the characters' screen until the game is seen, the same | unknown | unknown |
| a change of channel in the game | kept | sections 11 and 12 |
| LeafPeek starts after the game | unknown | unknown |

**Why another size ends both.** The book is not recognised there, so a player could log out and choose another world unnoticed, and the old one would stay. A player who changes the game's size in play loses the world until the next login at a known size.

**Why not at once.** On a Mac a window has other sizes while it is being minimized and restored: 1354 × 797, then 1039 × 652 and 1369 × 796 in `m0-interruptions-3-2026-12-02`, for 0.7 seconds at most between two pictures that count. So such a picture counts as none, and only 1.25 seconds of them end the world.

The 5 seconds: from play, going back and choosing another world takes longer. From the login's first picture to the game it took 8.5 seconds at the quickest. They begin at the last picture that shows the game, since a black one just before the pictures stop can already be the way out. Time in which the window is minimized does not count. Black pictures alone, with none missing, end nothing.

At the characters they would be too long: "Back", another world and the characters again fit into them. So 1.25 seconds end the world there, and also while the screen is black afterwards, since black does not prove that the game follows.

**A change of character** keeps the world, since another one can only be chosen on the channels' screen, with its scroll in sight. Seen twice, by one player on the Windows PC (`character-switch-there-and-back`, 2560 × 1440, 4 pictures a second): the game fades (0.25 s), black
(1.25 s), "Select a character" (2.0 and 2.5 s), black (0.5 s), the game. Neither the scroll nor the sign "Select a world/channel" was in sight, and no two pictures were more than 0.25 seconds apart. Black pictures count as pictures. That screen also has "Choose another world" and "Back", which
nobody pressed there; the scroll or the login then ends what is known.

**A picture sent in parts** can show none of these screens, so it does not count as a picture here, unless it shows the status bar: that is the game.

### 5. Why `channel` waited

*(Settled on 2026-12-25 by the recording and the owner's answers: sections 10 to 16. This is why part A does not offer it.)*

After entering, the channel can change without any screen before play. All that is known is how a **map** change looks: one or two wholly black pictures at 4 a second. A change of channel may look the same, or not be black at all, and at 2 pictures a second even a map change's black can be missed.

- Dropping the channel at each black picture would lose it at the first portal, so it would be of no use.
- Keeping it would be wrong after each change of channel.

So `tasks/change-channel.yaml` asks for recordings: closing the window without a change, a refused change, a real one, and the arrival. The window is not opened again at the end, since that would tell the new channel. Part B of the plan then settles two things from it:

1. **What ends the channel's validity**: the change-channel window having been open, a new channel chosen in it, or the arrival.
2. **Whether the window itself gives the channel**, which the request of 2026-12-06 asks for.

Until then the log says once for each entry: `world Windia, channel 27 chosen at login`. It says what was chosen, not where the character is now, so a later change of channel does not make it wrong. It rests on section 2's rules, and on two assumptions under "Risks": the box blocks clicks, and the channel chosen is the one entered. The owner can check it against the game.

**No other way to change the channel exists:** see "Answered by the owner".

### 6. How they are offered

- **`state.values`** holds `server`, and later `channel`, with the time they were read and `visible` False during play. Unknown means absent, as for every value.
- **A new event, `whereabouts_changed`**, carries `server` and `channel`, None where unknown. `value_changed` is not used: it never says that a value was lost, and helpers go by that.
- **The view's `values`** gets both, for displays.
- **The Market Analyzer** takes only values that are `visible` today (`main.py:118`), so part A changes nothing for it.

### 7. The Market Analyzer (part C)

It must not simply take the world once it is there:

- **All visits so far have none.** Its store looks for a shop's earlier visits with `server is ?`, so a known world would not find them, nor a visit from a day on which LeafPeek was started after the game. Noticed sales and remembered shops would break off.
- **Decided: which world a visit counts for.** Its own, when it has one. Else the only world in which its seller was ever seen. It stays unknown when the seller was never seen in a known world, or was seen in two.
- **So one shop is a seller in one such world.** Only two known, different worlds make two shops. A seller's visits that stay unknown beside two known worlds are a shop of their own.
- A visit takes the world when it begins and keeps it. Learning it during a visit fills it in and does not end the visit (`visits.py:340` ends it today). Losing it during a visit changes nothing either.

**Pieces seen sold.** `Store.sold` goes through each seller and world that it finds (`store.py:587`, `:606`). Once an unknown world matches Windia, both pairs of one seller would give the same visits, and each piece twice. The pairs are merged first, by the world each counts for.

**Two worlds' prices are never put together.** They are separate markets, and a player cannot buy in the other one.

- **A price is of one world:** the one the player is on. While that is unknown, it is the open shop's: its visit's own, or the only one in which its seller was seen. Else it is the world of the newest visit that has one, and the page says that it is assumed.
  *(Changed after the reviews of part C. It was always the newest visit's. A shop whose seller was seen only in the other world then had that market's prices beside its rows: one 50% too dear showed as 50% under the market. The visit itself counts for the seller's world already, so its prices now do too.)*
- **It counts** the visits that count for that world, and those of sellers never seen in a known world. It leaves out the visits of other worlds, and the unknown ones of a seller seen in two.
- **While no visit has a world, nothing changes:** all count, as today.
- **This is chosen once, where the store gives its rows.** What comes after can then go by the seller alone, as it does now, since a name is one character within a world **(assumption)**: the three shops that a value needs (`prices.py:145`, `:155`), `_newest_by_shop`, `_lowest_of_shops` and `_paid_in_shops` (`prices.py:112` to `:136`), `leave_out` (`:117`, `:134`), and the page's count of shops (`page.py:154`). A seller with both kinds of visits is thus one shop of the three.
- **The kept prices** (`main.py:391` to `:432`, `page.py:386`) get the world beside the seller, so that a change of world does not show the other market's.
- **What is no price stays whole:** the page's list of all visits, and its counts of records.
- **The page and `leafpeek price` name the world** once two are on record, and only then: in the figures at the top, above an item's figures, below the open shop and the list, in the empty texts, and in "Where" of the newest listings. The overlay does not, since its only line with room counts the visits of both.
- **A stored world that is no valid text** counts as none, and is taken out when the Market Analyzer next starts.

**What this cannot tell.** Visits from before this version have no world. A player who trades in Zenith too sees them in both markets, until they are older than the days that count: 7 or the player's own setting, 30 for equipment that takes scrolls, and no limit for the own last price.

**Known limits,** all of them only for a player of both worlds or of two versions:

- **A sale can leave the prices.** Windia 10, none 5, Windia 5: the visit without a world has the sale, and it counts for Windia. Once that name is seen in Zenith too, it counts for neither, and the sale is in no price.
  Letting a visit between two of the same world count for that world was weighed and left out. Which world a visit counts for would then hang on its place among the others, while every question to the store finds a shop's visits by seller and world alone. So all of them would have to change. And it would still be a guess: the visit between can be the one to Zenith.
- **A false sale stays.** None 10, Zenith 5, then Windia: the first visit counted for Zenith when the second was compared with it. What was noticed is not worked out again.
- **An older LeafPeek** that writes a visit after one with a world compares it with the last one without, so a sale can be stored twice.
- **A visit without a world within 60 seconds** of one of the same seller goes on with it, and takes its world, unless the name was seen in another one.
- **A first moment in a new world.** While only Windia is on record and the player is in Zenith, the page names no world until the first shop there is recorded.

### 8. What of the request of 2026-12-06 stays open

| Wanted | Where |
|---|---|
| the core reads the world and the channel | part A, from the screen before play |
| they are kept for the session and offered to all | part A for the world, B for the channel |
| they are read from the game's change-channel window | part B, section 11 |
| the player is asked to open it | part B: one quiet line in the Market Analyzer's panel while a shop is open and the channel is unknown; never a box over the game |

### 8a. More pictures while the channel screen is shown (part D)

At 4 pictures a second a double click can pass between two pictures, or leave its ring in one. While "Select a world/channel" is in sight, the Mac's and Windows' own capture takes about 8 a second.

- The player's setting `pictures_per_second` is not changed, neither in the file nor on a display. A player who chose more than 8 keeps that.
- It ends with the first picture that shows something else, and with a window that is gone.
- Pictures from a browser, or from a program that hands them over, set their own pace: nothing changes there.
- It is a step of its own, after part A works at 4 a second.

Decided while it was built:

- **It also ends** while the window is minimized, once pictures failed for 3 seconds, and after an error. Without this a capture that never succeeds would be tried twice as often for as long as it lasts.
- **It begins and ends with the very next picture.** The player's own setting holds one picture later, as before (`set_rate`).
- **For channels 3 to 6 it can be worse.** They are known only when no picture catches the box, and more pictures catch it more often (`implement/round-2-part-d.md`). Channels 11 to 14 were cured (section 9).

### 9. Corrected while part A was built

Each of these takes the more careful way, but for the first and the third, without which nothing or too little would be known.

- **A world's last channel.** The ring hides the C of its own cell's label (0.79 to 0.81 of the correlation), so "a label stands in its cell, or in a later one" failed for channel 40, and for Zenith's 10. The ringed cell's own label is now compared
  beside the ring, where it was 1.0 in the 12 sharp pictures.
- **How the characters are told from a scroll without a name** was not said. The scroll's two ends are pieces of their own: 0.827 or more while the scroll is there, 0.212 at most once it is gone. From 0.4 to 0.8 it cannot be told, which drops the choice.
- **A sign that cannot be told** has no row in section 4. The screen fades to black between the characters and the game, so this comes with a normal login. It keeps what was chosen, and drops a choice not made yet. Another world cannot be chosen without
  the scroll in sight.
- **Every picture of the channels must show the candidate's ring.** Section 1's three answers for each cell (without a ring, covered, cannot tell) came to the same in every row but one: a ring that cannot be told under the box dropped nothing. Now it does, so one rule is enough.
- **The world has a limit of its own:** no more than 1.25 seconds between the last picture that showed it and the characters. Section 3 named none.
- **The event's `channel` is always None** in part A. Section 6 has the event carry it, but it would be offered then, which section 5 rules out.
- **Channels 11 to 14 are read under the box** (part D's second round). The box covers 249 × 142 pixels from (559, 313) and leaves 409 to 426 of their ring's 602 free, but 50 at most at 3 to 6. Of the free ones the ringed cell had 0.951 or more, exact and as
  sent by browsers, and any other cell 0.261 at most, with the limits as they were. No login into one of these four was recorded, so a real ring of another channel was moved there.
  - **Their label can be hidden.** Then only a later channel's label proves that the channel exists, as in Windia. In a world that ended with one of these four it would stay unknown.
  - **They get 0.35 seconds, not 1.25.** With 1.25, a refusal and another choice while pictures failed gave a wrong channel that gave none before. With 0.35 this was gone. At 2 pictures a second they stay unknown for it, as before.
- **The hand can hide any ring.** Where it stood in the recordings, at least 0.95 of the ring was left. With its tip further left or lower in the cell too little is left, at every channel, and the channel is then unknown.
- **The ring has 602 pixels** with the limits for red as built: 0.949 or more of them in the ringed cell, 0.932 as sent from Windows, 0.176 at most in any other. In the blurred recording it is 0.975.

**Changed after the review of part A** (`review/round-1.md`):

- **A change of character keeps the world,** and the limit without pictures is 1.25 seconds from the characters until the game is seen (section 4).
- **A longer name.** Only 72 pixels were compared, so "WINDIA 2" would have been Windia. The 10 pixels after them must be even: paper has no difference there at all, the box's shadow 31 at most, and a letter is 100 darker or more. 60 is the limit.
- **The reader itself gives nothing** at a size without known places. It said there that the scroll is gone.

**Changed after the review of round 2** (`review/round-2.md`): one picture of another size no longer ends both, and the 5 seconds begin at the last picture of the game (section 4).

**Known limits, not built:**

- **A browser's share that stalls.** When a share gives no new picture, its page sends the last one again each second, whether the game stands still or the browser stopped giving any. The page cannot tell which. So such a picture counts, no limit runs, and a player who logs out and chooses
  another world meanwhile keeps the old one: 459 of 200,000 made-up evenings with many stalls. A game that stands still, or is minimized beside a browser, is sent again in the same way, so forgetting would lose the world in ordinary play.
- **At 1 picture a second, one missing picture at a change of character loses the world:** 2 seconds then lie between two pictures, more than the 1.25.
- **A wrong channel in the log.** After a refusal, another double click can fall between two pictures: ring 27 with the box, both gone, 9 with the box, and the characters, all within 1.25 seconds. It matters once `channel` is offered (part B).
- **A very short look at the characters** can pass between two pictures at 1 or 2 a second. The channel from before then stays, inside the engine only. It matters for part B too. The two real switches showed the characters for 2 seconds or more.
- **Pictures sent in parts** (`--less`) have a whole one only every 2 to 5 seconds. The world is then mostly lost at a change of character.
- **Another client shared from a browser** within 5 seconds has the same window number, 0, so it is taken for the same game, and keeps the world of the one before.
- **The game at a smaller size inside a whole screen of 1366 × 768.** If the game changes to a smaller size in full screen there, the login is drawn at a size that is not recognised, and the old world can stay after another was chosen. Seen with made-up pictures only; how the real game draws
  these screens there was never recorded. At 2560 × 1440, a common whole screen, pictures that show nothing known end the world after a limit (`fills` in `leafpeek/engine/whereabouts.py`). At 1366 × 768 that would lose the world in ordinary play whenever the status bar is covered for longer.
- **A longer name with a wide space** (more than about 15 pixels) before its next letter would still read as the known one.

## Part B: the channel in play

### 10. What the recording shows

`change-channel-1`, 2026-12-25: the Mac, 1366 × 768, 96 pictures, one about every 0.25 seconds. Pictures are numbered from 0.

| Pictures | What happens |
|---|---|
| 12 to 16 | The window opens; 28 is blue. In 16 channel 1 is blue and 28 is dark |
| 17 | The window is gone. No black. Channel 1 was refused |
| 31 to 35 | The same again. Here 1 was never seen blue: the last picture has it only lighter, under the mouse |
| 39 to 42 | Opened again; 28 is blue. In 42 channel 18 is blue and 28 is dark |
| 43 to 50 | Fading, five black pictures, fading in, the game |
| 52 to 65 | Opened again; **18 is blue**. The window is moved. In 65 channel 35 is lighter, under the mouse |
| 66 to 74 | The window is gone, fading, five black pictures, fading in, the game |

**The owner confirms that the recording ends on channel 35.** So both changes led to the channel that was clicked.

**The window** is about 568 × 210 pixels. Its title, "CHANGE CHANNEL", and the name "WINDIA" were the same to the last pixel in all 27 pictures with the window, at all three places. Eight cells a row stand 70 pixels apart, rows 22 apart.

**The cells** have four looks. The numbers are the share of a cell's 69 × 21 pixels that has exactly that colour, with the hand over some of them.

| Look | Colour | Its own share, at least | Any other look's, at most |
|---|---|---|---|
| plain | grey 177 | 0.58 | 0.01 |
| lighter: the mouse is on it | grey 201 | 0.60 | 0 |
| blue | red 54, green 170, blue 221 | 0.53 | 0 |
| dark, with a small triangle | grey 106 | 0.70 | 0 |

- **Nothing in a blue cell tells the current channel from a chosen one.** CH.18 chosen (42) and CH.18 current (56) differ only where the hand lies.
- **A full channel has no look of its own that was seen.** Channel 1 was plain, and was refused twice. Whether it was full is not known: the game only says that it cannot be entered now.
- **The hand stays where it clicked.** In 34 and 35, and in 65 and 66, it is at the very same place before and after the window went.

**The black screen** beside those of the four recorded map changes:

| | First to last black picture | Same map after it |
|---|---|---|
| change of channel, twice | 1.01 seconds | yes |
| map change, four times | 0 to 0.51 seconds | no |

Other recordings hold black screens of up to 1.4 seconds, around logins among them. So the length alone proves nothing.

**The minimap's picture** (128 × 110 pixels at 6, 72) was 0.85 alike before and after both changes of channel, and 0.06 at most over the four map changes. On one map it fell to 0.28 in 2.5 seconds of play. So "alike" speaks for the same place, and "not alike" says nothing.

**The map's name was not read in any of the 16 pictures tried here.** An announcement running across the top of the game darkens the minimap's head. So no rule may need the name.

### 11. Reading the window

- **Where it is:** its title is looked for in the whole picture, as other windows are. The foot with "CANCEL" is a second mark, for when the hand covers the title while the window is moved. Either one says that the window is open.
- **A cell's look** is the one that at least half of its pixels have. A cell with none is "cannot tell".
- **The current channel** is:
  1. the dark cell, when exactly one is dark. This holds whatever covers the other cells;
  2. else the blue cell, when exactly one is blue **and each of the other 39 is seen to be plain or lighter**. One cell that cannot be told may be the dark one, so then the current channel stays unknown;
  3. else unknown.
- **While the window stays open the current channel cannot change.** A second answer that differs from the first drops both.
- **The chosen channel** is the blue cell, when another cell is dark.
- **The pointed channel** is the lighter cell.
- **How many pictures:** one is enough in the game's own pictures, where every colour is exact. From a browser two new ones must agree.
- **The world** is the name in the head. It counts as the login's does, and replaces what was known.
- **A world whose name is not known, or a layout that does not fit,** gives neither. But the window was open, and section 12 goes by that. Zenith's window was never seen.

This also serves a player who started LeafPeek in the middle of play. Nothing else can tell them the world or the channel.

### 12. What a black screen does to the channel

Only the login and this window can change the channel (the owner, 2026-12-25), and both recorded changes went through a black screen. So in play the channel is asked about at each black screen, and at no other time **(assumption: no change comes without one)**.

**A. The window was not seen since the last black screen.** The channel is kept when one of these holds, else it is unknown:

- pictures came at most 0.35 seconds apart during the 3 seconds before. The window was in sight for 0.75 seconds or more each time, so it cannot have been missed;
- the map's name was read before and after, and is another one. A change of channel stays on the map **(assumption, seen twice)**.

**B. The window was seen since.** The new channel is known when **all** of these hold:

1. The first picture without the window came at most 0.35 seconds after the last one with it.
2. **The click was seen**, in one of two ways:
   - *chosen*: in the last picture with the window another cell than the current one is blue, and no third cell is lighter;
   - *pointed*: in that picture no cell is dark, so nothing else was chosen, one cell is lighter, **and in the first picture without the window the hand still points into that cell**.
3. The first black picture came at most 0.6 seconds after the window went.
4. The black screen lasted 0.75 seconds or more.
5. The game comes back in the same place: the minimap's picture is at least 0.6 alike.

Otherwise it is unknown, but for one case: more than 5 seconds after the window went, and with another map's name read, the window's current channel is kept.

**From the first black picture until the game is back, the channel is unknown.** Seeing the window again settles everything anew, and ends what was still being asked.

**While the window closes and nothing turns black,** as after a refusal, the current channel stays.

#### Is the cell under the mouse enough?

**Not by itself.** The hand crosses many cells in a quarter of a second. And 34 and 65 look alike, though one was refused and the other led to channel 35.

**With the hand still in that cell once the window is gone, and the black screen after it, it is.** The window closes at the second click, so the hand then stands where it clicked. The black screen tells the change from the refusal. In the recording this gives 35, as the owner confirms, and nothing after 34.

It stays unknown when the first picture without the window is already fading, since the hand is not found there, and when the hand has moved on.

#### Tried on the recording

With a script that is not kept. It did not have condition 4, the second mark, or case A.

| Pictures used | Answers |
|---|---|
| all | 28, unknown, **18** (from 50), unknown, **35** (from 74) |
| every second, both ways to begin | 28, unknown, 18 once the window was open again, unknown |
| every fourth, all four ways to begin | the same |

No wrong channel was given. Made-up orders of the same pictures:

| Order | Answer |
|---|---|
| in place of 66, a picture with the hand elsewhere | unknown |
| 66 left out, so that the first picture without the window fades | unknown |
| the window gone and no black | 18 stays |
| a refusal, then a black screen a second later | unknown |
| **a refusal, then a black screen at once, on the same map** | **1, which is wrong** |

Because of the last one, condition 4 was added: it rules out black screens as short as the recorded map changes. A long one on the same map still passes ("What stays unsure").

### 13. More pictures while the window is open

The input takes about 8 pictures a second from the window's first picture until 1 second after it went, as on the channel screen (section 8a). A double click then more often leaves the blue cell, or a picture between the window and the fading.

### 14. What part A left open

- **A real login agrees.** On 2026-12-25 the log said "world Windia, channel 17 chosen at login", and the owner was on 17.
- **A line in the log came too early.** 18 seconds before, the log said that the world's name cannot be read. One picture with the cells but no name is enough for that. It must come only when the channel screen goes by without the name ever being read.
- **A wrong channel after a refusal at login.** The limit of 1.25 seconds with the box becomes 0.6. A refusal, a second double click and the way to the characters would all have to fit between two pictures. At 2 pictures a second a login can still give its channel.
- **A very short look at the characters** between two pictures. Case A cures it: pictures that far apart keep the channel only with another map's name. And another character noticed in play, without the characters' screen having been seen, drops the channel.
- **2560 × 1440.** There a picture that shows neither the status bar nor a known screen ends the channel at once (`fills`). A wholly black one must no longer do so in play, or each portal would.

### 15. What is offered

- **`state.values["channel"]`**, a whole number, with the time it was read. `visible` is True only while the window shows it. Unknown means absent.
- **`whereabouts_changed`** carries the channel. It also comes when only the channel changes or is lost, so a change of channel gives two: lost, then known.
- **The view's `values`** gets `channel` beside `server`.
- **The Market Analyzer** takes it whether visible or not, as the world. "Where" and the visit's column then fill by themselves.
  - A visit takes the channel when it begins, or when it becomes known while the shop is open.
  - **A shop seen again within 60 seconds goes on with its visit,** and would keep the old channel as things are. If the channel was lost or changed meanwhile, the visit takes the present one, also when that is unknown.
  - Its panel shows one quiet line while a shop is open and the channel is unknown: "Channel not known: open Change Channel once". Never a box over the game.
- **What the window shows** (section 11) is not offered as a value. It is LeafPeek's own means.

### 16. Sizes, browsers and time

| | From the window | After a change |
|---|---|---|
| Mac, 1366 × 768 | yes | when the click was seen |
| Windows, 1366 × 768 | expected: the game draws the window itself | expected |
| 2560 × 1440, UI Size Ideal | expected: the interface is an exact double there, and readers get it halved | expected. The login gives no channel there |
| UI Size Default, taller than 768 | no, as for every reader | no |
| other sizes | read, but lost 1.25 seconds later, since a login would go unnoticed there | no |
| a browser, about 2 pictures a second | expected | **no: unknown until the window is opened again** |

- **From a browser** the cells were told apart in pictures made as Chrome sends them from a Mac and from Windows, at 1× and 2×: 0.44 or more for a cell's own look, 0.03 at most for any other. So a browser's limit is 0.35 instead of a half. A portal keeps the channel there only when both maps' names are read.
- **"Expected" is "Untested" in `docs/compatibility.md`** until a recording shows it. `tasks/change-channel-windows.yaml` asks for one at 2560 × 1440.
- **Time.** With the window closed, the search took 0.19 ms a picture at 1366 × 768, beside the other readers' searches. With it open, the script took 2.7 ms.
- **False finds:** none in 4,128 pictures of 13 other recordings.

### What stays unsure

- **Leaving the window and turning black at once.** The player chooses a channel, is refused or cancels, and within 0.6 seconds the screen turns black for 0.75 seconds or more on the same map, as perhaps with a scroll to the town they are in. LeafPeek would then name the chosen channel. No such case was recorded. The next look at the window puts it right.
- **"Pointed" rests on one change**, and "chosen" on one. The Windows recording adds more.
- **Whether Esc and Enter work in the window** is not known. The rules treat Esc like "CANCEL", and Enter with nothing chosen as no change.
- **The black screen was over a second long, but only twice.** A quicker change gives unknown, not a wrong channel.

## Answered by the owner, 2026-12-25

1. **Can the Cash Shop, a party or a shop search move a player to another channel?** No, none of them.
2. **How does a change of channel look?** Section 10.

## Acceptance criteria

Part A:

1. Replaying `login-channel-2026-12-25` gives one `whereabouts_changed` with a world: Windia, with channel 27 inside the engine and in the log. Zenith and 35 are never given.
2. `auto-new-level-digit-20261216-130102` gives Windia and 28.
3. `game-restart` gives Windia and 36, or nothing, but no other answer.
4. With every second picture of these three left out, and with only every fourth kept, each start of the count tried: the right channel or none.
5. Made-up pictures of the grid give each of the 40 channels its own number, exact and `chrome_like`, with the hand's picture over the ring's right side.
6. Made-up pictures and a clock that the test moves give each row of the tables in sections 2 and 4. By name: 27 ringed twice and then the box without a ring at 27 gives no channel; the ring on 4 twice and then the box gives none; the ring on each of 11 to 14 with the box gives that channel when the characters come within 0.35 seconds, and none after that; the box, the grid without it, and characters 0.75 seconds later give none; one picture at 1920 × 1080 in play drops nothing, and more than 1.25 seconds of them drop both; a window minimized and restored with the recorded sizes keeps both, in play and at the characters; a change of character with the recorded times keeps the world, and drops the channel. In made-up logins into all 40 channels, with refusals, double clicks and other worlds, at 4 and at 8 pictures a second, no channel is wrong, none that was unknown without the reading beside the box becomes wrong, and 11 to 14 are always known.
6a. In 100,000 or more made-up evenings, with changes of character and of world, refusals, gaps, parts, other sizes, a minimized window and 1 to 10 pictures a second, no wrong world is ever given. Stalls of a browser's share are left out (section 9).
7. A sent-again picture never counts as the second one. A picture sent in parts changes nothing.
8. The state's `server` survives a change of character, and `channel` is not in the state's values.
9. On the channel screen the whole reading takes at most 5 ms at 1366 × 768 (the trial script took 2.8); in play it does not run.
10. No committed piece shows a name, an ID or a whole picture.

Part C:

11. A visit without a world and an earlier or later one with "Windia" of the same seller are one shop; "Windia" and "Zenith" are two.
11a. A seller with both kinds of visits, who sold one piece that both saw, gives one line in `Store.sold`, and counts as one of the three shops.
11b. Three sellers in Windia and three in Zenith with other prices give two values, one for each world, and never one of six. `leave_out` in Windia leaves a seller of the same name in Zenith alone.
11c. After the world changes, no kept price of the other world is given, on the game or on the page.
11d. While the player's world is unknown, a shop whose seller was seen only in Windia has Windia's prices beside its rows, though the newest visit is Zenith's, and the next shop has its own.
11e. With one world or none on record, no text of the page names a world. With two, the title and the empty texts of an item do.
12. On a store whose visits all have no world, every value of the Market Analyzer's tests stays as it is.

Part D:

13. With a capture and a clock that the test moves, pictures come 0.125 seconds apart while the channel screen is shown, and at the player's pace before and after it. A setting changed meanwhile holds afterwards. A player's 10 a second stays 10.

Part B:

14. In all 27 pictures of `change-channel-1` with the window, the world is Windia and the current channel is 28 (12 to 42) or 18 (52 to 65). Chosen is 1 in 16, 18 in 42, and nothing elsewhere. The other 69 pictures give no window.
15. Replaying the whole recording gives 28, unknown at the first black picture, 18 at 50, unknown at the next black, and 35 at 74. Nothing else.
16. The same with every second and every fourth picture, each way to begin: no channel that is not the right one at that moment. After the last black it is unknown.
17. Made-up windows: each of the 40 channels as current, alone and with each of the others chosen, is read as itself. With the dark cell covered, the blue one is never called current. With any one other cell covered and no dark one, there is no current channel.
18. The window at its three recorded places, at the picture's corners and with a third of it off the picture gives the right answer or none. With only the title or only the foot in sight it still counts as open.
19. Each condition of section 12 B left unmet, one at a time, gives unknown. By name: the hand in the next cell; the first picture without the window fading; 0.36 seconds between the two pictures; a black screen of 0.5 seconds; another place afterwards.
20. The two refusals change nothing. Each of the four recorded map changes keeps a channel that was known, at the recorded pace. At every second picture it is kept only where both names are read.
21. **In 100,000 or more made-up evenings** with logins, refusals at login and in the window, double clicks, changes, cancels, portals, changes of character, gaps, and 1 to 10 pictures a second, no wrong channel is ever offered. The case named under "What stays unsure" is left out, and counted apart. At 8 pictures a second at least half of the double clicks give the new channel.
22. At 2560 × 1440, from doubled pictures, criteria 14 and 15 hold, and a portal keeps the channel.
23. From a browser, in made-up pictures of both systems at 1× and 2× and at each start, criterion 14 gives the same channels or none.
24. `channel` is in the state's values and in the view, and the event carries it. It is absent while unknown.
25. A visit that begins with a known channel has it. One that goes on within 60 seconds after a change never keeps the old one.
26. With the window closed, reading takes at most 0.5 ms more a picture at 1366 × 768, and 1 ms more from a browser's picture on the Mac. With it open, at most 5 ms more.
27. In every stored recording that shows no such window, none is found.
28. No committed piece shows a player's name or a whole picture. Tests on the recording skip where the data folder lacks it.
29. The log's line about a world whose name cannot be read: none when one picture shows the cells without the name and a later one reads it. One, when the channel screen goes by without the name ever being read.

## Risks

- **The world cannot change without the login screens (assumption).** The game shows no other way in these recordings.
- **The box blocks clicks on the grid (assumption).** If it did not, a channel clicked under it would empty the first one's cell in the next picture, unless the characters come first.
- **The chosen channel is the one entered (assumption).** If the game ever sends a player to another channel, for example when one is full, the ring would be wrong. Part B's window can check it.
- **The game changes the grid or adds worlds.** Then nothing is read, until its pieces are cut again.
- **Only 1366 × 768.** At 2560 × 1440 the first item knows the book, 1.875 times as large, but this reader's places were not measured there.
