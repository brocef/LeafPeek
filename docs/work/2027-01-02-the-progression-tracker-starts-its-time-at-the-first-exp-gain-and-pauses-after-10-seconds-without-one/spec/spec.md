# Spec: the Progression Tracker's time runs only while the player fights

## Capability changes

`plugins/progression-tracker` changes. What it says of two minutes away, and of the setting from 1 to 30 minutes, goes. In its place: the time runs from a sign of fighting to the next, a session waits for a fight after Start, after Resume and after 20 seconds without a sign, and the numbers per hour are per hour of fighting. Its gaps lose the sentence about monsters that hit a player who is away, and get the boss fight without MP.

## Problem

- **The time speaks of being there, not of fighting.** A session runs from the click on Start (`plugins/progression_tracker/session.ts`, `resume`) until two minutes pass without any sign of the player (`plugin.yaml`, `away_after_minutes`). Signs are also a window that opens, another map, a gain message and a click (`web/plugin-kit/src/helpers/presence.ts`, `WINDOWS`, `VALUES`, `hear`). So walks, shops and talks of up to two minutes lower the EXP per hour.
- **The owner wants the time to run only while they fight.** Their words are in the [request](../request/request.md): the time starts with fighting, stops when the player is idle, goes on by itself "once fighting begins again", and a session paused with the button waits for the button.
- **What was measured** is in [How long fighting goes without a sign](../resources/2027-01-02-how-long-fighting-goes-without-a-sign.md): 7.7 minutes of hunting, 24.4 minutes without fighting, and no boss fight.

## Goals

1. The session's time runs only while the player fights, told by EXP, MP and HP.
2. It goes on by itself at the next sign, in the same session, with all numbers as they stood.
3. Only the button ends a pause that the button began.
4. The player sees at once which of the two it is, and never sees the clock run back.
5. The words say that a number per hour is per hour of fighting.
6. Evenings of play tell whether 20 seconds are right.

## Non-goals

- **Reading anything new.** Damage numbers would close the gap at a boss, but they are not read, and other players' look alike.
- **A change of the plugin kit.** This is built with the kit as it is. What it lacked goes into the design of the new interface. `Presence` stays in the kit for other plugins; after this item none of LeafPeek's own uses it.
- **A second clock** for the whole length of an evening, or a number per hour of the day.
- **Counting sessions anew** that were kept under the old rule.
- **The plugin as a project of its own** is another item. Nothing here depends on it.

## Design

### 1. What is a sign

| Sign | Told by |
|---|---|
| EXP that rises | the event `exp_progress` with an amount above 0, or the value `exp` in the state |
| MP that falls | the value `mp`, against the last one that was read |
| HP that falls | the value `hp`, in the same way |

Nothing else is one: no window, shop, other map, gain message, death, level-up by itself, game that comes back, or click. HP and MP that rise are none. A level-up comes with an `exp_progress` above 0, so it counts although the EXP on the bar begins anew. EXP lost in a death is no sign.

**Each of the three may start the time, HP too.** What the choices cost, measured with the 20 seconds:

| Rule | Runs wrongly, of 692 s without fighting | Runs at the bosses in a town, 126 s, for a player who uses no MP |
|---|---|---|
| **All three start it (chosen)** | 25 s | 37 s |
| EXP and MP start it, HP only keeps it going | 18 s | 0 s |
| EXP alone starts it | 11 s | 0 s |

- **The cost of HP** is 7 seconds: a character left standing that was hit twice before it died. HP that only keeps a running time going would not help a player who stops in the middle of a fight, where the time runs already. It ends with the death or when the monsters leave.
- **Its gain** is the player without MP at a boss. HP is then the only sign before the kill.
- **EXP alone** is what the owner's later words rule out: "a boss fight is fighting".
- **A single false sign costs nothing,** because time runs only from one sign to another (2). Of the 10 truly false signs in 24.4 minutes, most stood alone.

### 2. The one rule

**The time between two signs counts if it is no longer than 20 seconds. All other time does not count.** So:

- After Start, and after Resume, the time stands still until the first sign. That first sign's gain counts.
- After 20 seconds without a sign the session waits. Those 20 seconds do not count either: the time ends at the last sign.
- The next sign starts it again by itself. Nothing is reset.

**This is one rule in place of two.** The pause for being away goes, with its two minutes, its signs and its two settings: whoever is away does not fight.

**Why 20 seconds and not 10.** In 7.7 minutes of hunting 10 seconds stopped the time wrongly once, and a second gap was exactly 10.0 seconds; 20 seconds stopped it never. Twenty cost no more wrong time than ten (26 seconds in 24 minutes, both). The longest gap while hunting was 14.5 seconds, and 23.4 on the way from one map to the next.

### 3. What the player sees: a clock that never runs back

**The time shown is the time up to the last sign.** It does not run on for 20 seconds to be taken back. While the player hunts it moves with each sign, every 1.1 seconds in the middle and within 2.4 seconds in 95 of 100 cases. In a short walk it stands, and at the next sign it has caught up. The numbers per hour go by the same time, so they do not sink during a silence and do not jump after it.

| | The panel's row (overlay and the plugin's page) | The card's first line (Overview) | Button |
|---|---|---|---|
| fights, or up to 20 s since the last sign | `session running         12 min 05 s` | `running, 12 min` | Pause, End |
| waits, after Start, Resume or 20 s | `waiting for a fight     12 min 05 s` | `waiting for a fight, 12 min` | Pause, End |
| paused with the button | `session paused          12 min 05 s` | `paused, 12 min` | Resume, End |

- **The words stand where the state stands already.** The line "You seem to be away. …" goes, and no row comes in its place, so nothing below moves when a session waits and goes on.
- **The card's last line stays free** for the request to show the inventory. That one is wanted most before the first fight, when the session waits.
- **The five minutes for that request** do not run while the session waits, as today (`tracker.ts`, `takeIn`).
- **For programs** `data.status` keeps its four words (`running`, `waits`, `paused`, `ended`), and `data.seconds` is the time shown.

### 4. The numbers per hour

- **Labels:** "EXP per fighting hour" and "mesos per fighting hour" on the panel, "EXP per fighting hour" and "Mesos per fighting hour" on the card. An hour of play with walks and shops gives less, and the label says why. With the switch off (6) they are "EXP per hour" and "mesos per hour", as today.
- **The card's unit and line below stay:** "last 10 min" and "… over the session". Both are of fighting time, as the label says.
- **From when on:** after 30 seconds of fighting, as today (`RateTracker.shortest`), and not 30 seconds after Start. Until then there is a dash. The 10 minutes' rate leaves out the first gain, since nobody knows how long it took. The session's average has it: with a kill every 8 seconds the average is about a quarter too high after 30 seconds, and 1 in 100 after 10 minutes.
- **Time to the next level** comes from that rate, so it is time of fighting. The documents say so.

### 5. Mesos and items

All that is gained between Start and End counts, but for what comes during a pause with the button. That holds before the first sign, while the session waits, and after the last one. Mesos per fighting hour then holds them as well: picking up after a fight is part of what the fight gave.

### 6. One switch, no number

- **New setting `only_while_fighting`,** on at first: "A session's time runs only while you fight: EXP that you gain, and MP or HP that falls. After 20 seconds without one it waits, and goes on by itself. Turn this off for a boss that you fight without MP: then the time runs from Start session to End, but for your pauses and the time without the game."
- **Why a switch at all:** it is the one way in which a player without MP can count a long boss fight (8). It also keeps the old answers checkable (9).
- **Why no number:** the log is to tell whether 20 is right for everybody. A number that each player must find is worse than one that is right.
- **Both old settings go.** What a player had set for them stays in the settings file and does nothing. Who had turned the pause off gets the new rule, and the release note says so.
- **Turned on or off in a session** it holds from then on. Turned off while the session waits, the time goes on from that moment and what was left out stays out. Turned on, the session waits for the next sign.

### 7. When no value is read

No reading is no silence. What is known then is only the EXP from before and after:

- **A gain of EXP stands for all the time since the EXP was last read before it.** If the EXP read at 100 and, after a covered bar, a hidden page or the wait for the level, reads higher at 160, those 60 seconds count, since their EXP counts too. Otherwise the numbers per hour would be too high. The silence of such a sign is only the time from the last sign to 100.
- **If the EXP has not risen,** the time without a reading is like any other time without a sign: up to 20 seconds count, and more do not.
- **MP and HP** have no such rule. They are compared across the time without a reading, and the 20 seconds go by the clock.
- **What a sign has closed stays closed.** If MP falls after 60 seconds without a reading and the gain is told only after that, the 60 seconds stay out. Time is lost then, and no EXP.
- **While nothing reads the session waits after 20 seconds** and says so. If the gain comes, the time jumps forward.

What this gives in each case:

| What happens | The time |
|---|---|
| Another map, 1 to 5 s without values | goes on, if the next sign comes within 20 s of the last. A longer way drops out |
| The Cash Shop, a shop, a long talk | waits from the last sign |
| Death | ends at the last hit. Waits until the next fight |
| Level-up, EXP begins anew | the gain is a sign. Where the EXP waits until the level reads, the whole wait counts once the gain is told |
| Another character, or a new login | no sign by itself. HP, MP and EXP of the old one are forgotten, so the change is no fall. The session goes on, as today, and waits for a fight |
| The game minimised or closed | does not count, as today, whatever is gained meanwhile. Afterwards the session waits if the last sign is 20 s old |
| The page hidden, pictures up to a minute apart | with each gain of EXP the time since the last picture counts |
| The computer's sleep | does not count, unless the EXP rose meanwhile |
| Somebody else's kill gives EXP through the party | counts as fighting. Nothing read tells it apart |

### 8. Bosses and slow fights

- **With MP, or when hit at least every 20 seconds,** the time runs, without the player setting anything. The longest gap in MP alone was 14.8 seconds.
- **Without MP and without hits** none of the three signs comes. The time stands from 20 seconds after the last one, taken back to it, until the kill. The boss's EXP then counts and the fight's time does not, so the numbers per hour are too high. With hits now and then it is between the two: at the rate of hits in the recordings, 77% of such a fight would be missing.
- **What the player can do:** turn `only_while_fighting` off before the fight. The documents and the setting's own words say so.
- **No recording holds such a fight,** so this is worked out and not measured.

### 9. Sessions, files and old answers

- **Pause and End change no number.** Both leave the time at the last sign. The click itself is no sign.
- **Events that come just after the click** and are from before it still count, as today, and their sign too.
- **A kept session stays as it was counted:** `current.json` and `sessions.jsonl` keep their form. One that is taken up again is paused; after Resume the new rule holds. Its average then mixes the time of both rules.
- **A crash** loses at most what came since the last save, as today. Silence is never in a saved session, so nothing has to be saved when a session begins to wait.
- **The answer book of version 0.3** (`rust/books/tracker-played.jsonl.gz`) is not changed. It is played with the switch off. Tried today, with the present plugin and `pause_when_away` off: of 491 runs 473 are as in the book, 6 are those already named in `tracker-otherwise.json`, and 12 differ only through the old rule: a wait, or its line in the log. These 12 get a small book of their own, made with the plugin as it is before this change ([plan](../plan/plan.md), step 1).

### 10. The log

For each silence of more than 10 seconds one line, when a sign ends it: `no sign of fighting for 14 s, then MP`. The sign is one of EXP, MP and HP. No name, map, amount or time of day of its own is in it. There is none for the wait after Start or Resume, and none with the switch off. 10 to 20 seconds say whether 15 would do, and a heap of lines just above 20 says that 20 is too short. It takes the place of today's line `no sign of the player for …`.

### 11. How it is built

- **`plugins/progression_tracker/fighting.ts`,** new: a class `Fighting` takes each state and event and gives the sign in it, or null: `{ at, from, words }`. `from` is when the EXP was last read before the gain, and else `at`. It holds the last HP and MP and the last two readings of EXP, and no time limit.
- **`session.ts`** holds the last sign and the 20 seconds. Its `leftOut` has the reason "idle" in place of "away". It is open from the last sign on for as long as the session lasts, which is what makes the time shown that of the last sign, with no other change to the lengths and rates. Tried in a scratch program with the kit's `Stretches` and `RateTracker`, 300 evenings by chance: the time never fell, always equalled the sum of the gaps of at most 20 seconds, and no rate moved during a silence. At a sign within 20 seconds it is cancelled and begun anew at the sign; otherwise it is ended at `from` and begun anew at `at`.
- **`card.ts`** makes its numbers anew at most every 10 seconds, and at once when `leftOut.since` changes. That would now be at every sign, so it goes by the status in its place.

### Turned down

- **A clock that runs on and is taken back by up to 20 seconds.** It looks broken, and every number per hour would sink and jump with it.
- **Two rules,** 20 seconds for fighting and two minutes for being away: the second never does anything.
- **`Presence` with 20 seconds.** Its signs cannot be chosen, and a window or a walk to another map would start the time.
- **Silence that runs only while values read.** Ten minutes in the Cash Shop would count as fighting.
- **A town or the market rules fighting out.** It would have prevented one false sign, and is wrong when bosses are let loose in a town.
- **Gain messages as a sign.** They had the same longest silence as EXP, and come from a party while the character stands.

## Acceptance criteria

Each is a test in `plugins/test/`, with made-up play, unless it says otherwise.

1. **Start waits.** After Start session the status is `waits` and the time 0, for an hour without a sign. Each of an EXP gain, an MP fall and an HP fall alone starts it, and the time begins at that sign.
2. **No other sign.** An opened and closed inventory, a shop, another item under the mouse, another map, each gain message, a death, HP and MP that rise, another character, a game that comes back, and a click on Not now: none starts the time or keeps it going.
3. **The limit.** Two signs 20.0 s apart: the time between them counts. 20.25 s apart: none of it does, and the session has waited.
4. **It goes on by itself** (the owner's). After a wait the next sign sets it running with no click: same session, same `started`, EXP, mesos, items and seconds as before the wait, and the seconds go on from there.
5. **The button holds** (the owner's). After Pause ten signs of each kind change nothing: status `paused`, same seconds, same EXP. After Resume the session waits, and the next sign starts it.
6. **Never back.** In evenings by chance, over every drawing of a session, `seconds` never falls, and the time shown equals the sum of the gaps of at most 20 s between signs, worked out apart from the plugin.
7. **Which of the two.** The panel has `waiting for a fight` and the card `waiting for a fight, …` while it waits, both have `paused` after the button, and the panel has the same number of rows running and waiting.
8. **Per fighting hour.** One kill of 100 EXP every 2 s for 10 minutes, with a shop of 5 minutes in the middle, gives the same EXP per fighting hour as without the shop. No rate is shown before 30 s of fighting. Labels are as in section 4, with the switch on and off.
9. **Mesos and items** before the first sign, during a wait and after the last sign are in the session's sums. During a pause with the button they are not.
10. **No reading is no silence.** EXP unread for 60 s and then higher: the 60 s count. Unread for 60 s and the same: they do not. The same with no pictures at all, with pictures a minute apart, and with a level-up whose EXP waits for the level.
11. **Another character** with less HP and MP: no sign. A level-up with less EXP on the bar: a sign.
12. **The switch.** Off: the time runs from Start, and the book's 473 runs and the 12 in the new book are answered as they stand there. Turned in the middle of a session: as section 6 says.
13. **Kept sessions** of 0.4.0 (`tests/from_0_4_0`) are taken up with their seconds, and a settings file with both old settings makes no notice.
14. **The log** has one line for each silence above 10 s, in these words, and none for the others.
15. **On the screen,** in the browser tests (`tests/browser/overview.test.mjs`): the card with "waiting for a fight, 12 h 24 min" and the new labels keeps its height at each width tested there.
16. **On recordings** (on this PC, no test): the values that were read from the five hunting recordings, played through the plugin, give no wait inside a stretch of hunting.

## Risks

- **Little was measured:** one character that pays MP for nearly every attack, and two gaps decide between 15, 20 and 30 s. The log line is there for this. The number is one constant.
- **A boss without MP** gives numbers that are too high, as said in section 8. Whether the switch is enough is for the owner.
- **Party EXP keeps the time running** for a character that only stands by.
- **Many small stretches:** an evening can have hundreds of waits, and the rates look through all of them at each drawing. Tried with the kit's own classes: 0.14 ms a drawing at 1,000 waits.
- **Other programs** that read `data.status` now meet `waits` right after Start, where they met `running`. In this repository those are tests only (plan, step 3).
