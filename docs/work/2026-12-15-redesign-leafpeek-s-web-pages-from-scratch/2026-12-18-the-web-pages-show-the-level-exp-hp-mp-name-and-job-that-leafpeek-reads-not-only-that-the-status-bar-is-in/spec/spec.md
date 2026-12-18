# Spec: the web pages show the status bar's values

## Capability changes

| Capability | Change |
|---|---|
| `tools/plugins-web-page` (See the plugins on a web page while LeafPeek runs) | changed: the Overview also shows the level, EXP, HP, MP, name and job, and says when one is an older value or was not read |
| `apps/displays` (Show plugins on my own display) | changed: the view holds these values (`values`), each with its age when it is not read now |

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
2. An older value is never shown as if it were read now, and a value never read is said to be so.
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
- `age` is `null` when the value was read in the last picture. Otherwise it is how many whole seconds ago it was last
  accepted, 0 or more. It is counted on the host's clock, so two computers whose clocks differ still agree.
- A value not read since this character's play began is left out.

The key is not called `status_bar`, because the view already has a `status_bar`: the place of the bar's top.

### Decision 3: a "Status bar" card, first on Overview

The card comes before the plugins' cards, so it is seen at once. It is as wide as they are and uses the existing `Pairs` part,
so it needs no new style. It always has the same six lines, in this order:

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

### Decision 4: current, older and never read

| What happened | What the line shows |
|---|---|
| Read in the last picture, or less than a second ago | the value, in the normal colour |
| Last accepted a second ago or more | the value in the look's `remembered` colour (violet), with "last known 12 s ago" under it |
| Never read since this character's play began | "Not read", with the mark `?` in the `unknown` colour |

- **One value is covered**, by the mouse or a window: its line becomes an older value after a second. The others stay current.
- **The status bar is gone**, or no picture arrives: all six become older values. "What is read" and the line about the
  connection already say why, so the card does not repeat it.
- **Another character, or the game is opened again**: the engine forgets the old values, so the lines say "Not read" until the
  new ones are read. While the engine is checking whether the character is the same, the old values stay, shown as older.
- **LeafPeek itself stops answering**: the whole page is dimmed under a banner, as today.

The one second matters for two reasons. Without it a mouse crossing the bar would make lines flicker. And when only the level
cannot be read, the engine often works it out from the EXP: that level is accepted from this very picture, with age 0, and
should not look old.

### Decision 5: the character's name is shown, also with `--network`

- Only computers the owner named can open the page, and they can already do everything on it, including changing settings.
- The name is not new to them. While the Debugger is on, the view those computers get already carries it, in the Debugger's
  label (`name_text`, `leafpeek/plugins/debugger/main.py:28`), though the page does not draw it.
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
2. Given stand-in values last read 12.7 seconds ago and not visible, `age` is 12. A `read_at` later than now gives 0, not a
   number below 0.
3. Before any picture, `values` is `{}`. A value outside the ten names (such as `inventory` or `exp_format`) is never in it.
   The view is still valid JSON with `allow_nan=False`.
4. With the example values, the card "Status bar" is the first card on Overview, with the six lines in the order and the form
   of Decision 3's table. It is there when every plugin is off and when there is no plugin.
5. A value with age 0 looks the same as one with age `null`. With age 12 its line has the class `lp-tone-remembered` and the
   text "last known 12 s ago". With `hp` at age 3 and `hp_max` at age 5, the HP line says "last known 5 s ago".
6. With `values: {}`, all six lines say "Not read" with the class `lp-tone-unknown`. With `hp` but no `hp_max`, the HP line
   does too.
7. With only `character_name_folded`, the Name line shows it with "I and l look the same". With both names it shows
   `character_name` and no such note.
8. `readView` gives `values: null` for a view without the key, and Overview then has no "Status bar" card. Malformed entries
   are dropped as described above, and nothing throws.
9. No file under `leafpeek/plugins/`, and neither `leafpeek/host/overlay_layout.py` nor `leafpeek/host/screen.py`, changes.
10. `tests/test_built_app.py` passes: the committed app was built from these sources.
11. `docs/displays.md` describes `values` and says that the named computers see the character's name.

Criteria 1 to 8 fail today: the view has no `values` and Overview has no such card (checked on 6af08e3b). For criterion 1, the
engine's own values for `level-41` were printed and are those listed.

## Risks

- **A value that is read but not yet accepted.** When a value changes in an unusual way, the engine waits for a later picture.
  The old value then shows as current for a few pictures. This is how every plugin sees it too.
- **More views from a host in a process of its own.** While a value is old, its age changes once a second, so a view is written
  each second instead of every 2 seconds. That is far below the limit of 10 a second.
- **A level that is worked out** looks like one that was read. The engine accepts it only when the EXP makes it certain enough,
  and the plugins use it the same way.
- **Two items change Overview or `docs/displays.md` at once.** The home-network item is at qa and describes the same page;
  whichever lands second merges the text.
