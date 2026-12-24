# Spec

The Progression Tracker leaves out the time in which the player is away, from their last sign on, and goes on by itself with their next one.

## What was measured

On the Windows computer, on 2026-12-24: every stored set of pictures with times (22 sets, about 21 minutes, most of four pictures a second), the times in the Market Analyzer's database, and the pictures kept in `debug`. Codes and times only.

**The longest time without a sign, while the player surely played:**

| Sign | Grinding, own window (180 s) | Grinding, from a browser (269 s) | Shopping, from a browser (308 s) |
| --- | --- | --- | --- |
| EXP changes | 42 s | 3 s | never seen |
| MP falls | 44 s | 8 s | never seen |
| gain messages | 42 s | 2 s | never seen |
| a window opens or closes | 29 s | none opened | 22 s |
| the player's dot on the minimap moves | 18 s | 7 s | cannot move in a shop |
| **all signs of decision 1** | **2 s** (4 s, where gain messages that fade and the status bar's short absences are not taken for signs) | **2 s** | **22 s** |
| only those from the status bar, the gain messages and the minimap | 18 s | 2 s | 63 s, the longest unbroken stretch |
| the same without the dot | 41 s | 2 s | 63 s |

- **The dot is the best single sign.** It is the only yellow one: two fixed colours (255, 238, 34 and 255, 221, 68). It was found in 687 of 719 pictures of grinding, and from a browser in 233 of 240 of grinding and all of 268 of shops (in five of these with a second yellow thing beside it). While the character stood still it moved in none of 779 pictures (263 in shops, where nobody can walk; the others are sets picked because nothing moves in them); walking, it moved in most.
- **It needs the open minimap.** With the small one (three sets, 167 s) there is no dot.
- **Standing in town without doing anything,** five short sets show no sign for 17 to 20 seconds, which is their whole length or nearly.
- **In a shop only the shop gives signs.** Without its readers a player who looks through shops gives none for as long as they stay in one; in the database such visits lasted up to 5 minutes and a half, with one of 19 minutes that held the absence below.
- **HP and MP that rise are no sign:** they rise by themselves every 10 seconds or so, also in a shop. HP that falls can be a monster hitting a character that stands alone, but also a fight without MP.
- **One stretch in which the player was surely away:** a shop with an item under the pointer, 23:56:55 to 00:02:21 or longer, and the same dot since 23:46. The shop, the item's box and the dot stood still. The chat, the other players and the background moved.
- **The camera's movement is not good enough:** the background moves by itself, and between two pictures of the absence above it was off by a few pixels.

**On the Mac,** its three longest recordings, measured by the Mac session with `tools/measure_silences.py` (6f5070f7):

| Recording | One dot found in | Longest without any sign | Without the dot |
| --- | --- | --- | --- |
| grinding, 211 s | 817 of 847 pictures | 1 s | 3 s |
| looking through windows, 304 s | none of 955 | 28 s | 28 s |
| standing, while display settings were tried, 370 s | all 741 | **153 s** | 153 s |

- The dot has the same two colours there.
- **Two known cases in which somebody who is there is taken for away.** In the second recording every sign came from windows and item details: where those are not read, there is none for 304 seconds. In the third nobody played: at two minutes the session would wait for half a minute. Both cost only time (decision 6).

**What this cannot tell:** no recording of play is longer than about six minutes, there is one character only (about level 50, fighting close by), and no recording of an absence with full pictures. So the time below is chosen with a wide margin, and is tried in real play before it is called done.

## Decisions

1. **Signs of the player**
   - EXP that rises; a gain message of EXP, mesos or items;
   - MP that falls, HP that falls;
   - the dot at another place, by at least one pixel of the interface;
   - another map;
   - where they are read anyway: a shop, the inventory or an item's details opening or closing, another page of a shop, another item under the pointer;
   - the game coming back after it was minimised or closed (`game_window_found`, or `capture_resumed` where the pause was for a minimised window). A capture that failed for a moment and goes on is none;
   - a click on the tracker's own buttons; a new character.
2. **No signs:** HP and MP that rise, EXP that falls (a death), chat, other players, the background, the rows of a shop and the mesos in the inventory. The last two change in the player's own shop when somebody buys.
3. **It rests on what is always there.** The status bar, the gain messages and the minimap are enough. LeafPeek will soon read only what a running plugin or an open page needs (an item of 2026-12-24); the tracker asks for these three, and never for a shop or a description only to look for a sign. So with the Market Analyzer off, who looks through one shop for more than two minutes is taken for away. Nothing is gained in a shop, so no gain is lost by it, and the length leaves out some minutes of shopping.
4. **Two minutes** without a sign, and the player is away. While grinding, the longest time without any sign was 2 s, without the dot 41 s; while shopping 22 s with the shop's signs. It can be set from 1 to 30 minutes. A longer time costs little: since the time is left out from the last sign on, only the figures shown until then are too low.
5. **In doubt it runs on:**
   - HP that falls counts always, since a fight at close range without MP may show nothing else. The price: a character left standing among monsters that hit it is not found to be away.
   - Two new pictures more than 5 seconds apart say nothing of the time between them, so the two minutes begin again with the later one. A browser's page in the background never makes the player away. It is measured by `new_picture_time`, which a picture sent twice does not move.
   - An absence already found is not ended by such a gap, only by a sign, and the time is left out from the last sign on.
   - A status bar that does not read is no sign, and stops nothing: on the login screen after a lost connection the session waits too, after two minutes.
   - EXP gained in a party without playing keeps the session running.
6. **Backdated and lossless.** The session's length and both rates leave out the time from the last sign to the next. The next sign ends it before its own gain is counted, so that gain counts in full. A state can arrive before the event of its gain, so an absence ends at the time of the picture, not at the time of the message.
   - **The rates' ten minutes are ten minutes that count.** `RateTracker` took the last ten minutes by the clock, so after 12 minutes left out there was no rate for half a minute (measured). The branch `rates-count-time` mends that by itself.
   - **While the game is minimised** the tracker tells the rates of the break only when it ends, so until then they sink on the panel: after nearly 10 minutes to a sixteenth (measured), after 12 to 0. During an absence of either kind the panel asks for the rates at the time at which it began.
   - **A pause by mistake costs only time.** The session waits but is not paused: EXP, mesos, items and deaths are all counted meanwhile, and only the clock leaves the time out. So the gains stay exact, and the rates come out a little too high, by the time left out.
7. **Pause by hand is another thing.** It stays until Resume, and nobody looks for signs meanwhile. Pause by hand during an absence ends the length at the last sign.
8. **The game minimised or closed** goes on to leave its time out at once. Where the player was away already, the time from the last sign stays left out: the earlier of the two counts, and only the next sign ends it.
9. **What the player sees:** in place of `session running` it says `session waits` and below it "You seem to be away since 14:05. It goes on by itself." The buttons stay Pause and End. The rates and the length stand as they were at the last sign. The Overview's card says the same line.
10. **Settings** of the plugin: `pause_when_away` (on) and `away_after_minutes` (2).
11. **One finding for all.** `leafpeek.helpers.presence.Presence` takes each state and event and says since when the player is away, or None. The tracker uses it now. The older item, which sends fewer pictures, uses the same one later, with a shorter time of its own; it must then keep sending one at least every 5 seconds, or decision 5's gap hides every absence.
    - **The tracker's log** gets one line for each silence of more than 30 seconds in a running session: how long it was, and which sign ended it. No name, no map, no value. After an evening of play that settles the two minutes better than any recording.
12. **The dot is a new value of the minimap's reader,** `minimap_dot`: its place in pixels of the interface, from the "WORLD" button, which the reader finds already. The reader's area holds only the title's 66 rows today; the dot gets an area of its own, below the title and left of the button's right end. A running session needs the minimap, which the item on reading only what is needed must know. It is not announced as an event, since it changes with nearly every picture. It is read only where the minimap is open and exactly one whole dot is found; a dot partly under another one is unread. Finding it took 7 ms in a first try over the whole corner; built, it may cost at most 1 ms a picture.

## Not in this item

- **Chrome's `IdleDetector`.** It stays with the older item, with its permission question. It tells of the whole computer: "idle" is a sure absence, but "active" does not mean that the game is played.
- **Being in town, shopping, talking** is not away, as far as signs are read. Who stands in one place for two minutes and only chats, or rests between two fights, gives no sign and is taken for away. Nothing is gained then, so only the length and the rates change. To be asked of the owner when they have tried it.
- Never keys or the mouse, by any way, on any system (design section 2).

## Criteria

1. Over all stored sets on both computers, each unbroken stretch by itself, the player is never away with 60 seconds as long as the shop's and the windows' signs are there, but for the Mac's recording of display settings. Without them, and without the dot, never while grinding.
2. 60 minutes of gains, 12 minutes without a sign, then gains again: the length is 60 minutes, and this gain is counted. EXP per hour is the same just before the absence, during it, at the first gain and one minute later, but for what that gain adds. The same with a minimised game.
3. In that session the figures change once when the two minutes are over, back to the last sign, and then stand still.
4. Each sign of decision 1 ends an absence, tested one by one. Each of decision 2 does not, tested one by one.
5. New pictures 10 seconds apart for an hour, without a sign: never away. One a second: away after two minutes. A gap of a minute, or a capture that fails and goes on, during an absence: still away, from the same last sign.
6. The game minimised during an absence, and an absence that begins after the game came back: no second counts twice, none is lost, in either order.
7. By hand paused: no sign resumes it. A session that waits and is ended is kept with the length up to the last sign.
8. An absence is saved when it is found: LeafPeek stopped or crashed at any time after that leaves no second of it in the kept session. One that was not found yet stays in, two minutes at most.
9. With `pause_when_away` off, all is as today, to the same bytes in the kept session.
10. The dot: the real pictures give the same place while the character stands still, and none on the small minimap, in own captures and in a browser's at double size. A second yellow thing or a covered dot gives no place.
11. `leafpeek check-rules` passes; no function that asks for the state of the input is used.
12. The overlay and the web page show the line of decision 9, in the look's colours, and no card moves when it comes or goes.
13. A pause by mistake loses nothing but time: gains of every kind during a session that waits are all counted, tested for EXP, mesos, items and a death.
14. The log has one line for each silence of more than 30 seconds, with nothing but the seconds and the sign's name.
15. In real play of at least 30 minutes the owner is never taken for away while playing, and one absence of 5 minutes or more is left out. (qa)
