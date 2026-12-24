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
| **all signs of decision 1, and the dot** | **2 s** (4 s, where gain messages that fade and the status bar's short absences are not taken for signs) | **2 s** | **22 s** |
| only the status bar, the gain messages and the dot | 18 s | 2 s | 63 s, the longest unbroken stretch |
| **the same without the dot, as built** | 41 s | 2 s | 63 s |

- **The dot is the best single sign, and is not needed** (decision 2). It is the only yellow one: two fixed colours (255, 238, 34 and 255, 221, 68). It was found in 687 of 719 pictures of grinding, and from a browser in 233 of 240 of grinding and all of 268 of shops (in five of these with a second yellow thing beside it). While the character stood still it moved in none of 779 pictures (263 in shops, where nobody can walk; the others are sets picked because nothing moves in them); walking, it moved in most.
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

1. **Signs that the player is there:**
   - EXP that rises; a gain message of any kind;
   - MP that falls, HP that falls;
   - another map, where the map is read anyway;
   - where they are read anyway: a shop, the inventory or an item's details opening or closing, another page of a shop, another item under the pointer;
   - the game coming back after it was minimised or closed (`game_window_found`, or `capture_resumed` where the pause was for a minimised window). A capture that failed for a moment and goes on is none;
   - a click on the tracker's own buttons; a new character.
2. **No signs:** HP and MP that rise, EXP that falls (a death), chat, other players, the background, the rows of a shop and the mesos in the inventory. The last two change in the player's own shop when somebody buys. A gain message that only fades is no new one.
   - **The dot on the minimap is not used in this version** (decided with the Mac session on 2026-12-24). Without it grinding was silent for 41 s at most, against two minutes. What is lost: who only walks for two minutes on one map is taken for away, which costs only time. What is saved: a new reader, an area that the overlay must keep clear, and false signs from other yellow marks. What was learned is in `leafpeek.work/2026-12-24-the-player-s-own-dot-on-the-open-minimap-as-a-sign-that-somebody-plays`.
3. **It rests on what is always there.** The status bar and the gain messages are enough. LeafPeek will soon read only what a running plugin or an open page needs (an item of 2026-12-24); the tracker asks for nothing only to look for a sign. So with the Market Analyzer off, who looks through one shop for more than two minutes is taken for away. Nothing is gained in a shop, so no gain is lost by it, and the length leaves out some minutes of shopping.
4. **Two minutes** without a sign, and the player is away. While grinding, the longest time without a sign of the status bar or the gain messages was 41 s; while shopping 22 s with the shop's signs. It can be set from 1 to 30 minutes. A longer time costs little: since the time is left out from the last sign on, only the figures shown until then are too low.
5. **In doubt it runs on:**
   - HP that falls counts always, since a fight at close range without MP may show nothing else.
   - Two pictures more than 5 seconds apart say nothing of the time between them, so the two minutes begin again with the later one, and an absence found afterwards begins there too: after 20 minutes of pictures 10 seconds apart and then two minutes of steady silence, two minutes are left out and not 22. A browser's page that is put to sleep in the background never makes the player away.
   - **No picture for as long as the two minutes or longer** (decided by the Mac session after its review): the first picture after it is compared with the last one before it. With a sign in it somebody played, and the time counts; without one the player was away since the last sign. This is for a computer that slept: Python's clock on Windows is `QueryPerformanceCounter`, which by Microsoft's documentation counts the time of standby and hibernation too. It also covers a browser's page that was put to sleep.
   - **A picture handed in again is a picture:** a share gives none while its window stands still or is minimised (`docs/displays.md`), and the page then sends the last one again. That is time without a sign, and it counts towards the two minutes. So the gap is measured by `picture_time`, which moves with a repeated picture, and never by `new_picture_time`.
   - An absence already found is not ended by a gap, only by a sign, and the time is left out from the last sign on.
   - A status bar that does not read is no sign, and stops nothing: on the login screen after a lost connection the session waits too, after two minutes.
   - EXP gained in a party without playing keeps the session running.
   - **So two kinds of absence are never noticed:** a character that monsters hit, until it dies, and one that gets a party's EXP. The second is an assumption, told to the owner.
6. **Backdated and lossless.** The session's length and both rates leave out the time from the last sign to the next. The next sign ends it before its own gain is counted, so that gain counts in full. A state can arrive before the event of its gain, so an absence ends at the time of the picture, not at the time of the message.
   - **One list of the stretches left out,** merged where they touch or overlap, for the length and for both rates, whatever each was left out for: the game minimised or closed, a capture that failed, an absence. Today `_follow_the_game` takes each stretch from `seconds` as it ends, and a backdated absence would take the same time again: with the last sign at 40, a failed capture from 50 to 54 and the next sign at 300, the length would be 36 and not 40.
   - **Pauses by hand stand on the same list, and the length is all the time since the start less what the list covers** (changed while building, agreed with the Mac session). The spec had them on the list for the rates only, since the length added up the runs between Resume and Pause. With one sum over one list nothing can be taken off twice, whatever overlaps.
   - **The length forgets nothing.** A `RateTracker` with a list of its own drops a stretch once it is older than two of its windows, and with that list the length would grow back. So the session's list is kept whole, and its rates only read it.
   - After a restart the length begins with the kept seconds and an empty list.
   - The rates' ten minutes are ten minutes that count, and a stretch that goes on is on the list from its beginning. So the rates stand still during it, without being asked for another moment.
   - **A pause by mistake costs only time.** The session waits but is not paused: EXP, mesos, items and deaths are all counted meanwhile, and only the clock leaves the time out. So the gains stay exact, and the rates come out a little too high, by the time left out.
7. **Pause by hand is another thing.** It stays until Resume, and nobody looks for signs meanwhile. Pause by hand during an absence ends the length at the last sign.
8. **The game minimised or closed** goes on to leave its time out at once. Where the player was away already, the time from the last sign stays left out: the earlier of the two counts, and only the next sign ends it.
9. **What the player sees:** in place of `session running` it says `session waits` and below it "You seem to be away. The last 7 min do not count. It goes on by itself." The minutes grow. No time of day, since a server can stand in another time zone. The buttons stay Pause and End. The rates and the length stand as they were at the last sign.
   - **The Overview's card** says the same line, at once and not after 10 seconds. It comes after the tracker's notice and before the request to show the inventory.
10. **Settings** of the plugin: `pause_when_away` (on) and `away_after_minutes` (2). Turned off during a wait, the session goes on from that moment, and what was left out until then stays left out.
11. **LeafPeek restarted during a wait:** the session is there as after any restart, paused and with "kept from before; click Resume to go on". Its length ends at the last sign.
12. **One finding for all.** `leafpeek.helpers.presence.Presence` takes each state and event and says since when the player is away, or None. The tracker uses it now. The older item, which sends fewer pictures, uses the same one later, with a shorter time of its own; it must then keep sending one at least every 5 seconds, or decision 5's gap hides every absence.
    - **The tracker's log** gets one line for each silence of more than 30 seconds in a running session: how long it was, and which sign ended it. No name, no map, no value. After an evening of play that settles the two minutes better than any recording, and tells whether the dot is wanted.

## Not in this item

- **Chrome's `IdleDetector`.** It stays with the older item, with its permission question. It tells of the whole computer: "idle" is a sure absence, but "active" does not mean that the game is played.
- **Being in town, shopping, talking** is not away, as far as signs are read. Who stands in one place for two minutes and only chats, or rests between two fights, gives no sign and is taken for away. Nothing is gained then, so only the length and the rates change. To be asked of the owner when they have tried it.
- Never keys or the mouse, by any way, on any system (design section 2).

## Criteria

1. Over the stored sets of play on both computers, each unbroken stretch by itself, the player is never away with 60 seconds as long as the shop's and the windows' signs are there, but for the Mac's recording of display settings. Without them, never while grinding. (Needs the owner's recordings, so it is run by hand with the script of the plan's step 5, not in the tests.)
2. 60 minutes of gains, 12 minutes without a sign, then gains again: the length is 60 minutes, and this gain is counted. EXP per hour is the same just before the absence, during it, at the first gain and one minute later, but for what that gain adds. The same with a minimised game.
3. In that session the figures change once when the two minutes are over, back to the last sign, and then stand still.
4. Each sign of decision 1 ends an absence, tested one by one, and what it gained is counted in full: EXP, mesos, items. A death during a wait is counted. Each of decision 2 does not end one, tested one by one.
5. Pictures 10 seconds apart for an hour, without a sign: never away. One a second: away after two minutes. A gap of a minute, or a capture that fails and goes on, during an absence: still away, from the same last sign. The case of decision 5 with 20 minutes in doubt leaves out two.
6. **The same picture handed in again** for ten minutes, once a second, as from a browser whose window stands still or is minimised, with no `capture_paused`: away after two minutes, and the length ends at the last sign.
7. **No second is left out twice, and none is lost,** in every order of the last sign, the two minutes, the next sign, and a stretch without the game, for each reason of a pause: before the absence, across its beginning, inside it, across its end, touching it. The case of decision 6 gives 40. With a pause by hand and Resume before, inside and after; over a session of three hours with an absence in its first ten minutes; and after a restart. Compared with a plain second-by-second count over random sessions. The length is never less than 0 and never shown so.
8. By hand paused: no sign resumes it. A session that waits and is ended is kept with the length up to the last sign.
9. An absence is saved when it is found: LeafPeek stopped or crashed at any time after that leaves no second of it in the kept session. One that was not found yet stays in, two minutes at most. After the restart the player sees what decision 11 says.
10. With `pause_when_away` off, all is as today, to the same bytes in the kept session, but for what decision 6 mends. Turned off and on during a wait: as decision 10 says.
11. `leafpeek check-rules` passes; no function that asks for the state of the input is used.
12. The overlay and the web page show the line of decision 9, in the look's colours, and no card moves when it comes or goes. The card shows it in the first drawing after it is found.
13. The log has one line for each silence of more than 30 seconds, with nothing but the seconds and the sign's name.

**Seen in use, not by a test (qa):** in real play of at least 30 minutes the owner is never taken for away while playing, and one absence of 5 minutes or more is left out.
