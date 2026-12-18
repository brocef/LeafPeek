# Spec: the web pages show the status bar's values

## Capability changes

| Capability | Change |
|---|---|
| `tools/plugins-web-page` (See the plugins on a web page while LeafPeek runs) | changed: the Overview also shows the level, EXP, HP, MP, name and job, and says when one is an older value or was not read |
| `apps/displays` (Show plugins on my own display) | changed: the view holds these values (`values`), each with its age when it is not from the newest picture |

No taxonomy term changes.

## Problem

The owner shared the game from a browser, opened the plugins' page and said: "The plugins and settings appear, but I don't see
the HP/MP/etc values". LeafPeek reads them, but no page shows them:

- The Debugger sends them only as labels to draw on the game (`leafpeek/plugins/debugger/main.py:26-35` and `boxes`, `:261-292`).
  The pages do not draw those labels, on purpose.
- The Debugger's panel has events and items only (`draw`, `:311-314`).
- The view has where each value was read (`areas`), not the value (`leafpeek/host/host.py:214-229`).
- Overview's "What is read" says only "in the picture" or "not in the picture" (`web/library/src/pages/Overview.tsx:43-64`).

With a browser there is no overlay, so the page is the only place these values could be seen.

## Goals

1. Overview shows the name, job, level, EXP (amount and percentage), HP and MP, whichever plugins are on.
2. An older value is not shown as if it were read now, and a value never read is said to be so. The one exception is the few
   seconds before LeafPeek itself says that no picture arrives (Decision 4).
3. Nothing changes on the overlay.

## Non-goals

- **Other values that only the overlay shows.** I looked at every label the built-in plugins draw. The map's name and the gain
  messages are also only labels of the Debugger. The owner did not name them, and the gain messages have an item of their own.
- **Why a value was not read.** The Debugger's labels say that. The reason is not dependable enough for players: a covered HP
  is reported as "unreadable", not "covered" (tried on 2026-12-18).
- **The Debugger**, its panel and its labels: unchanged.
- **A setting** that hides the values or the name.
- **Changes to what is read**, or to how the engine accepts a value.

## Design

### Decision 1: the values are the core's, on Overview, not in the Debugger's panel

Two places were weighed.

**The Debugger's panel** is the smaller change: a few lines of Python, and no change to the view or the pages. It is not
chosen, for these reasons:

- The Debugger is a tool for checking what is read. A player who turns it off would lose their HP and MP again.
- A panel's parts are drawn on the game too. With the overlay, each value would be there twice: above the game's own text and
  in the Debugger's card. That card shows 14 lines at most (`MOST_LINES`, `leafpeek/host/overlay_layout.py:40`), so six or
  seven new lines would push out half of what it lists today. A plugin cannot send a part to the web pages only.

The limit on a panel's size (1,500 entries, `MOST_PANEL`) is not a reason either way: seven more entries are nothing.

**Overview, from the core's own values** is chosen. The redesign's main spec already gives Overview "the core's status", and its
approved mockup names level, HP, MP and EXP beside the status bar. The cost is one new key in the view, one small card, and
building the app again. The server's pages will use the same library, so they get the card too.

### Decision 2: the view's new key, `values`

`values` is an object. Its names are the game state's own: `level`, `exp`, `exp_percent`, `hp`, `hp_max`, `mp`, `mp_max`,
`character_name`, `character_name_folded` and `job`. Each is `{"value": …, "age": …}`:

- `value` is the last value the engine accepted, a number or a text.
- `age` is `null` when the value is current: its `read_at` is at or after the time of the newest picture. Otherwise it is how
  many whole seconds ago it was last accepted, 0 or more. It is counted on the host's clock, so two computers whose clocks
  differ still agree.
- A value not read since this character's play began is left out.

The key is not called `status_bar`, because the view already has a `status_bar`: the place of the bar's top.

**Why not `visible`.** The game state's `visible` says that a value was read in the last picture, not that it was accepted
(`observe`, `leafpeek/engine/state.py`). It is wrong here in both directions:

- An EXP that is read but not accepted is `visible`, while the value kept is the old one. It would look current without limit.
- A level worked out from the EXP is accepted from this very picture but not `visible`. With 1.1 seconds between pictures it
  would turn into an older value before each next picture.

`read_at` is right in both: the engine sets it to a picture's time only when it accepts the value from that picture.

**The time of the newest picture** is a new attribute of the engine's state, `StateView.picture_time`. `Engine.process` sets it
after the values and after `reading`:

- After a picture, it is that picture's time.
- After an observation without a picture, it is `None` as soon as `reading` says `no_picture`. Every value then has an age.
- After a brief failure, which leaves `reading` as it was, it stays as it was too. `reading` waits 3 seconds (`FAILING`,
  `leafpeek/engine/loop.py`) before it says that a capture that failed or timed out gives no picture.

The last point differs from the review's rule, which made it `None` after every observation without a picture. Decision 4 says
why ("One picture fails").

`view()` reads `picture_time` before it takes the snapshot. If the engine handles a picture between the two, new values are
compared with an older time and are current. The other order would make a new value look old.

### Decision 3: a "Status bar" card, first on Overview

The card comes before the plugins' cards, so it is seen at once. It is as wide as they are and uses the existing `Pairs` part.
That part needs one new line of style: without it, a value with a note under it was not at the right edge (seen at implement).
The card always has the same six lines, in this order:

| Line | Example |
|---|---|
| Name | Somebody |
| Job | Bandit |
| Level | 41 |
| EXP | 244,913 (75.53%) |
| HP | 1,381 / 1,381 |
| MP | 985 / 1,140 |

A line made of two values needs both, and takes the older age.

**A name with a capital I or a small L.** The game draws these two letters the same, so `character_name` is never read for such
a name. The card then shows `character_name_folded`, in which every I is written as l, with the note "I and l look the same".
Otherwise these players would always see "Not read".

**When both names are there, the newer one is shown**, and `character_name` when they are equally new. A current name is newer
than one with an age. For one character the two are always equally new, since they are read from the same place. They differ
only after a change to a character with an I or an l that the engine did not notice: `character_name` then stays the old
character's, and gets older, while `character_name_folded` is the new one's. Always preferring `character_name` would show the
old character's name for as long as the new one is played.

### Decision 4: current, older and never read

| What happened | What the line shows |
|---|---|
| Accepted from the newest picture (`age` is `null`), or less than a second ago (`age` is 0) | the value, in the normal colour |
| Last accepted a second ago or more | the value in the look's `remembered` colour (violet), with "last known 12 s ago" under it |
| Never read since this character's play began | "Not read", with the mark `?` in the `unknown` colour |

- **One value is covered**, by the mouse or a window: its line becomes an older value after a second. The others stay current.
- **The status bar is gone** from a picture that does arrive: all six become older values after a second. "What is read"
  already says why, so the card does not repeat it.
- **The game is opened again**: with local capture, the engine forgets the old values, so a line says "Not read" until its new
  value is read; from a browser, which never says that the window is gone, each old value stays, with an age, until it is
  replaced or a check finds another character.
- **LeafPeek itself stops answering**: the whole page is dimmed under a banner, as today.

The one second keeps lines from flickering with local capture, at 4 pictures a second: the mouse crosses the bar, or a level-up
waits for the next picture. From a browser, with a second or more between pictures, a value that one picture does not give does
turn violet until the next one. That is true: it is then more than a second old.

#### Cases the rule was checked against

Each was run on 2026-12-18 through the real `GameState` or `Engine`, with made-up readings at fixed times. The 3 seconds a
browser's pictures may be missing were read from the code, not timed.

**A value read and accepted in every picture, 1.1 seconds apart.** Always current, also just before the next picture.

**A level worked out from the EXP.** Always current, together with its EXP.

**An EXP read but not accepted for a long time.** The level and the EXP are accepted together, so both lines get an age, and it
keeps growing. Two ways to get there: the level cannot be read while the EXP is under 0.5%, or a lower level is misread in
every picture while the name is read. HP, MP, name and job stay current. If the name is not read, a lower level starts a check
for another character instead (below), and every line gets an age.

**A value held for confirmation**, as at each level-up. The old level and EXP have an age until the next picture confirms the
new ones. At 4 pictures a second nothing is seen. At 1.1 seconds both lines are violet for one picture, with "last known 1 s
ago" or "2 s ago". This is right: what the card shows is then the old level.

**One picture fails on local capture.** The review's rule, `None` after any observation without a picture, gives a wrong result
here. A capture that times out takes a whole second (`grab(…, 1.0)`, `leafpeek/engine/inputs.py`), so every value would be 1
second old at once, and all six lines would flash violet until the next picture. The smallest correction is the one in
Decision 2: `picture_time` follows `reading`, and a brief failure changes neither.

**Captures go on failing on local capture.** The values stay current for 3 to about 4 seconds after the first failure, until
`reading` says `no_picture`. The card and the line about the connection then change on the same observation. A window that is
minimized, off the screen or gone is said at once, so the values have an age at once.

**Pictures stop arriving from a browser.** Nothing tells the engine at once. It notices after 3 seconds without a picture
(`LOST`, `leafpeek/engine/inputs.py`). Until then the values stay current; then all six lines turn violet, starting with "last
known 3 s ago".

**A change to a character whose name can be read, from one whose name can be read.** The first picture with the new name starts
a check, and all the old values have an age. The next picture with that name confirms it, the engine forgets the old values,
and a line whose new value is not read yet says "Not read".

**A change of character when a name has an I or an l.** `character_name` cannot tell the engine, so it depends on the level:

- *The new level is lower.* The engine checks for up to 30 seconds of visible status bar (`NAME_WAIT`,
  `leafpeek/engine/state.py`). All the old values stay for that time, with an age that grows. Then they are forgotten. When the
  new character's own name can be read and the old one's could not, this takes one picture instead.
- *The new level is higher, or the same, and the status bar was away for less than 10 seconds.* No check starts, and nothing is
  forgotten. Each new value replaces the old one when it is accepted; the old level and EXP have an age while they wait. A value
  that is not read, such as a covered job, stays the old character's, with an age that grows.
- *The status bar was away for more than 10 seconds.* A check of up to 30 seconds runs, as for a lower level. With the same
  level and no less EXP, the engine then takes it for the same character and keeps what is not read.

So it is not always true that another character's lines start at "Not read". The rule is right in each of these: no old value
looks current. That the engine misses such a change is a fault of its own, with an item (2026-12-03, "Notice a quick change to
another character when the name cannot be read"). The only correction this card needs is in Decision 3: the newer name is shown.

### Decision 5: the character's name is shown, also with `--network`

- Only computers the owner named can open the page, and they can already do everything on it, including changing settings.
- A name without an I or an l is not new to them. While the Debugger is on, the view those computers get already carries it, in
  the Debugger's label (`name_text`, `leafpeek/plugins/debugger/main.py:28`), though the page does not draw it.
- A name with an I or an l is new to them. That label is made from `character_name` only, and never carries the folded form. The
  other reasons here hold for such a name just as well, so it is shown too.
- A server that runs LeafPeek for a player already gets whole pictures, which show the name.
- Hiding it only for other computers would make two versions of one page, which protects nothing.

`docs/displays.md` will say plainly that the named computers also see the character's name and values.

### Reading the new key leniently

The library's `readView` gives `values: null` when the key is missing or not an object, as from an older host, and Overview
then leaves the card out. An entry is dropped when its `value` is not a number or text, or its `age` is neither `null` nor a
whole number of 0 or more: it is not known whether such a value is current, so it must not look current.

## Acceptance criteria

1. After the engine reads the test picture `level-41`, `host.view()["values"]` has level 41, exp 244913, exp_percent 75.53,
   hp 1381, hp_max 1381, mp 985, mp_max 1140 and job "Bandit", each with `age` `None`. Both names are left out, since that
   picture's name is not read.
2. Given stand-in values, `age` is `None` when `read_at` is equal to or later than `picture_time`, and it is 12 when `read_at`
   is 12.7 seconds ago and before `picture_time`. Both hold with `visible` true and with `visible` false. When `picture_time` is
   `None`, every value has a number; a `read_at` later than now gives 0, not a number below 0.
3. Before any picture, `values` is `{}`. A value outside the ten names (such as `inventory` or `exp_format`) is never in it.
   The view is still valid JSON with `allow_nan=False`.
4. With the example values, the card "Status bar" is the first card on Overview, with the six lines in the order and the form
   of Decision 3's table. It is there when every plugin is off and when there is no plugin.
5. A value with age 0 looks the same as one with age `null`. With age 12 its line has the class `lp-tone-remembered` and the
   text "last known 12 s ago". With `hp` at age 3 and `hp_max` at age 5, the HP line says "last known 5 s ago".
6. With `values: {}`, all six lines say "Not read" with the class `lp-tone-unknown`. With `hp` but no `hp_max`, the HP line
   does too.
7. With only `character_name_folded`, the Name line shows it with "I and l look the same". With both names equally new it shows
   `character_name` and no such note. With `character_name` at age 0 or 40 and `character_name_folded` at age `null`, or at 40
   and 3, it shows the folded name with the note.
8. `readView` gives `values: null` for a view without the key, and Overview then has no "Status bar" card. Malformed entries
   are dropped as described above, and nothing throws.
9. No file under `leafpeek/plugins/`, and neither `leafpeek/host/overlay_layout.py` nor `leafpeek/host/screen.py`, changes.
10. `tests/test_built_app.py` passes: the committed app was built from these sources.
11. `docs/displays.md` describes `values` and says that the named computers see the character's name.

Criteria 12 to 16 give the engine observations at fixed times, with made-up readings, and look at `host.view()["values"]` just
before the next observation is due:

12. *Read but not accepted.* After a picture with level 41, pictures 1.1 seconds apart give the same readable name, level 31 and
    an EXP. `level`, `exp` and `exp_percent` keep the old values, with an age that grows; it is 33 or more after 30 such
    pictures. `hp` has age `None` in each.
13. *Worked out.* After a picture with level 41, pictures 1.1 seconds apart give the EXP but no level. `level` is 41 with age
    `None` in each. A value read and accepted in every picture has age `None` in each too.
14. *Held.* With level 42 in the second and third picture, 1.1 seconds apart, `level` is 41 with an age after the second, and 42
    with age `None` after the third.
15. *Another character, with only `character_name_folded` read.* With a lower level, every old value has an age after the first
    picture of the new character, and still after 25 seconds. With a higher level, the old `level` and `exp` have an age after
    the first picture, and the new ones have age `None` after the second.
16. *No picture.* After one failure that timed out, every age is still `None`. It is a number once failures have gone on for
    `FAILING` seconds, and at once after a minimized window or `stream_lost`. The next picture that is read gives `None` again.

Criteria 1 to 8 and 12 to 16 fail today: the view has no `values` and Overview has no such card (checked on 6af08e3b). For
criterion 1, the engine's own values for `level-41` were printed and are those listed.

## Risks

- **A level-up seen from a browser** turns the level and EXP lines violet for one picture, about a second (Decision 4).
- **An error in the engine itself.** When handling a picture raises an error, neither the values nor `picture_time` change, so the
  values stay current while the error repeats. `reading` behaves the same way today. A reader's own error is caught before that
  and only leaves its value unread. This change does not add a guard for it.
- **The Debugger's labels** still go by `visible`, so for an EXP that is not accepted its label and this card can disagree. That
  has an item of its own.
- **More views from a host in a process of its own.** While a value is old, its age changes once a second, so a view is written
  each second instead of every 2 seconds. That is far below the limit of 10 a second.
- **A level that is worked out** looks like one that was read. The engine accepts it only when the EXP makes it certain enough,
  and the plugins use it the same way.
- **Two items change Overview or `docs/displays.md` at once.** The home-network item is at qa and describes the same page;
  whichever lands second merges the text.
