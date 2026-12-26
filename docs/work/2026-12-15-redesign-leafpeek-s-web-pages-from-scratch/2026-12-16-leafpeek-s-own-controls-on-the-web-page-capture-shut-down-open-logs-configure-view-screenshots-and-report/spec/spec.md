# Spec: LeafPeek's own controls on the web page

Written 2026-12-21, against `main` at `7c7e73b0`; corrected the same day by its review (the item's comment 20261222T043008Z).
Nothing under `leafpeek/platform/` and no dependency changes.

## In short

The web app gets one more page, **Controls**, with Capture, Report an issue and Shut down. Each owner's form under Settings gets
**Open settings file** and **Open log**. They work only in a browser on the computer that runs LeafPeek. A page opened from another
computer at home can report an issue, and says where the rest is.

One item, not two: the parts share one message, one check and one page. The plan has a point (after its step 6) where everything but
Capture and View screenshots works, if it must stop early.

## Capability changes

| Capability | Change |
|---|---|
| `tools/web-page-controls` (Control LeafPeek from its web page) | new: capture the game's picture at once or after a delay, open the captures, logs and settings files, report an issue, and shut LeafPeek down, from the page |
| `tools/plugins-web-page` | changed: names the Controls page and what the page says once LeafPeek was shut down |
| `tools/settings-window` | changed: its last sentence, on what a player without the overlay does, names the Controls page |
| `tools/overlay` | changed: Capture is no longer said to be on the overlay only |
| `host/logs` | changed: a log can be opened from the page |
| `tools/browser-share/home-network` | changed: says what a page on another computer cannot do |
| Taxonomy `web-app` | changed: its description lists the Controls page |

## Problem

What the code does today, for a player who starts a plain `leafpeek run`:

1. **None of these controls is on the page.** They are buttons of the overlay's settings window
   (`leafpeek/host/settings_window.py`), which exists only with `--overlay` (`leafpeek/tools/run.py:109-141`).
2. **Shutting down needs the console**: Ctrl+C there is the only way.
3. **A capture cannot be taken at all.** `Clips.capture` (`leafpeek/frames/clips.py:100`) is called only by the overlay.
4. **The page has no way to ask.** `/send` passes every message to `Host.send` (`leafpeek/host/web_page.py:143`), which takes only
   messages for the core and the plugins (`leafpeek/host/host.py:289-305`). The captures and the program's loop belong to
   `leafpeek run`, not to the `Host`.
5. **The page cannot tell a shutdown from a fault.** It says "LeafPeek is not running. Start it with leafpeek run."
   (`web/library/src/pages/sentence.ts:15`), in the tone for something bad.

## What each control does, and will do

"Here" is a page open in a browser on the computer that runs LeafPeek. "Elsewhere" is a page opened from another computer, which only
`leafpeek browser-app --network` allows; `leafpeek run` listens on its own computer only (`run.py`, `_run`).

| Control | In the settings window today | On the page, here | On the page, elsewhere |
|---|---|---|---|
| Capture | saves the newest picture of the game as a recording of one picture, at once or after `capture_delay` seconds; a second click cancels the wait (`screen.py:244-266`) | the same, on Controls; not with `browser-app` | not offered; refused |
| View screenshots | opens the `recordings` folder (`targets.py`) | the same, beside Capture | not offered; refused |
| Configure | opens the owner's settings file in a text editor | **Open settings file**, on the owner's form under Settings, where every setting can already be changed | not offered; refused |
| Open logs | shows the owner's log in Finder or Explorer | **Open log**, on the owner's form; the core's also on Controls | not offered; refused |
| Report issue | opens LeafPeek's issues page in this computer's browser (`targets.py:14`) | a link, on Controls | the same link: it opens on the computer you are at |
| Shut down | a second click within 4 seconds stops LeafPeek (`screen.py:240`) | on Controls, after a confirmation in the page | not offered; refused |

With `browser-app`, Shut down stops `browser-app` only; the share goes on. The files are those in `<data folder>/browser-app`.

**Why elsewhere is refused.** A folder would open on a screen nobody is looking at. A LeafPeek shut down from there could not be started
again from there. There is no password on the home network (`docs/displays.md`, "What they can do"), so what another computer can do stays
as small as it is.

**Why `browser-app` has no Capture.** It keeps no pictures (`browser_app.py:41-54` has no `Clips`). Keeping pictures that came through a browser is the server's part 9, with consent.

## Goals

1. A player with a plain `leafpeek run` can do from the page everything in the table above.
2. No web site, no plugin's page and no other computer can use these controls.
3. The page says what came of each: the capture's name and folder, why something failed, and that LeafPeek was shut down.
4. The hosted server gets none of it without doing anything.

## Non-goals

- **Hide all drawings**: it is about the overlay.
- **Text size and Show on game**: the overlay's own, chosen on the overlay.
- **Showing a capture's picture on the page, or a list of captures.** Whole frames show other players' names and chat. Finder shows them.
- **A report that takes a picture for the player.** See "Capture and reports from a page".
- **Starting or restarting LeafPeek from the page.** Nothing runs that could answer.
- **One countdown shared by the page and the overlay.** Each keeps its own; both at once save two captures, which does no harm.
- **A password or a secret in the address.** See "Safety".
- **The settings window**: unchanged.

## Design

### Where the controls stand

```
+----------------------+----------------------------------------------------------+
| (mark) LeafPeek      |  Controls                                                |
| + Reading · 4 a sec. |                                                          |
|                      |  +- Capture --------------------+ +- Report an issue --+ |
| Overview             |  | Saves the game's newest      | | Say what you saw    | |
| PLUGINS              |  | picture.                     | | and what you        | |
|  Progression Tr.  o  |  | Wait [ 5 ] seconds first     | | expected.           | |
|  Market Analyzer  o  |  | [Capture] [View screenshots] | | LeafPeek 0.1.0      | |
|  Debugger         .  |  | Capture in 4 …               | | [Report an issue]   | |
| YOU                  |  | or: saved capture-2026…      | | [Open LeafPeek's    | |
|  Settings            |  |     in ~/LeafPeekData/…      | |  log]               | |
|  Controls        <-- |  +------------------------------+ +---------------------+ |
|                      |  +- Shut down ------------------------------------------+ |
|                      |  | [Shut down LeafPeek]                                 | |
| On this computer     |  +------------------------------------------------------+ |
+----------------------+----------------------------------------------------------+

Settings, one owner's form, first line:   [Open settings file] [Open log]
```

After pressing Shut down LeafPeek, the card's button gives way to:

```
Shut LeafPeek down?
Reading and every plugin stop, and whatever LeafPeek draws on the game goes. You start it again with leafpeek run.
These settings could not be saved, and are lost when LeafPeek stops: Font set (LeafPeek).
[Shut down]  [Keep it running]
```

- The command named is the one LeafPeek was started with (`started_with`): `leafpeek run` or `leafpeek browser-app`.
- The line about settings is there only when the view's `unsaved` names some. It gives each setting's label and whose it is.

The approved mockups (`../spec/mockups/`, from the parent item's folder) show none of these controls, so this place is new.

### The message

One new message type, `control`, posted to `/send` like every other. It has exactly the keys shown; anything else is refused.

| Message | Does |
|---|---|
| `{"type": "control", "do": "capture", "delay": 5}` | saves the newest picture after `delay` seconds, a whole number from 0 to 30 |
| `{"type": "control", "do": "cancel_capture"}` | ends the wait |
| `{"type": "control", "do": "open", "what": "logs", "owner": "core"}` | opens a place: `what` is `logs`, `configure` or `screenshots`; `owner` is `core` or a plugin's name (only `core` for `screenshots`) |
| `{"type": "control", "do": "shut_down"}` | shuts LeafPeek down |

- **The message never holds a path or an address.** The program looks the place up (`LocalTargets`), as the settings window does.
- **The delay is in the message**, not read from the setting: a number typed just before the click might not have been applied yet. The
  field sends nothing by itself. LeafPeek remembers the last wait asked for until it ends, and gives it in the view (changed 2026-12-26:
  the core has no `capture_delay` any more, since the overlay keeps its own).

### Who handles it

A new class `OwnControls` (`leafpeek/host/own_controls.py`) belongs to the program, not to the `Host`. `leafpeek run` and `browser-app`
make one and give it to the page's server; `Host`, `Host.view()` and `Host.send()` do not change.

- The server gives a `control` message to `OwnControls`, with whether the connection came from this computer. Without `OwnControls`, the
  message goes to `Host.send`, which refuses it as it does today.
- **An owner is checked before anything is looked up.** `owner` must be `core` or the name of a plugin the host has, compared as
  whole text. `logs.where` joins it into a path, so `"../../../other"` would otherwise name a file outside the data folder.
  `logs.where` also refuses, by itself, a name that is empty, `.` or `..`, or whose file would not be directly in the plugins' logs
  folder, since others call it. It lists no letters: a plugin's folder on a Mac may have a colon or a backslash in its name.
- `OwnControls` checks the message on the server's thread and only notes what was asked. The program's own loop does it at its next step:
  within about 0.1 seconds in `leafpeek run`, 0.5 in `browser-app`. So places open and captures begin on one thread, as they do now.
- The same place asked for twice before the loop gets to it opens once.
- Each request taken is one line in the core's log ("asked on the web page: shut down").
- **Once `stopping` is true, every `/send` message is refused**, a click or a setting too. The check and the passing on to the host
  are done under one lock with the setting of `stopping`, so a message answered 204 is always in the host's queue before the host
  stops, and `Host.stop` handles what is queued.
- **The order of ending is the same in both programs**: `stopping` is set, the host stops, and only then does the server close. So
  the page can still ask for the view, and learn that LeafPeek is shutting down, while the plugins save.

### Answers

Nothing new: `/send` answers 204, or 400 with a sentence. The page's connection already turns these into `{taken: true}` or
`{taken: false, reason}`.

That is the same shape as the server's `D` answer (`{"ask", "taken", "reason"}`, the server epic's spec, "Answers"), so part 1 builds
nothing for this item and this item builds nothing for part 1. `E` stays for a message that is itself wrong.

204 means "asked", not "done". What came of it is in the view.

The refusals:

| When | Sentence |
|---|---|
| from another computer | "Only a page on the computer that runs LeafPeek can do this." |
| the program does not offer it | "This LeafPeek cannot do that." |
| a capture while one waits or is being written | "A capture is already under way." |
| cancelling with none waiting | "No capture is waiting." |
| an unknown owner | "There is no plugin 'x'." |
| a wrong shape, key or number | "Not a message LeafPeek understands." |
| anything after shutting down began, of any type | "LeafPeek is shutting down." |

### What the view gains

The page's server adds one key, `controls`, to the view it answers. `Host.view()` never has it, so `leafpeek host-process`, the hosted
server and `leafpeek overlay` never see it, and a page without it draws no Controls entry and no file buttons.

| Key | Here | Elsewhere |
|---|---|---|
| `here` | `true` | `false` |
| `can` | what is offered: `capture`, `screenshots`, `configure`, `logs`, `shut_down`; `browser-app` has the last three | `[]` |
| `started_with` | `leafpeek run` or `leafpeek browser-app` | the same |
| `version` | LeafPeek's version | the same |
| `report` | the issues page's address (`targets.ISSUES`, so it is written once) | the same |
| `captures_in` | the captures' folder, with the home folder as `~`; `null` without Capture | `null` |
| `capture` | `null`, `{"state": "counting", "left": 4}`, or `{"state": "saving" \| "saved" \| "failed", "text": …}` | `null` |
| `wait` | `{"last": 5, "most": 30}`: the seconds last asked for, and the most; `null` without Capture | `null` |
| `told` | why a place could not be opened, `[{"text", "tone"}]`, each for 10 seconds | `[]` |
| `stopping` | `true` once LeafPeek is ending, whoever asked | the same |

No path of the computer that runs LeafPeek reaches another computer.

### Safety

**What protects messages today.** The `Host` and `Origin` rows were checked by running `own_post` on each case; the others are read from
the code and its tests (`tests/test_web_page.py`).

| Who tries | What stops it |
|---|---|
| A web site the player visits | The browser itself writes `Origin` on every POST, and a page cannot change it. It must be the page LeafPeek serves (`quiet_server.py:102`). |
| A web site whose own name points at this computer | `Host` must be `127.0.0.1` or `localhost`, with the port |
| A site that shows LeafPeek's page in a hidden frame to catch a click | The app's `frame-ancestors 'none'` (`web_page.py:21`): browsers do not draw it there |
| A plugin's own page, in its frame | Its `Origin` is `null`, which is refused; the app passes on only its plugin `click`s |
| A computer that is not listed | Its connection is closed unread (`quiet_server.py:188`) |
| **Another program on this computer** | **Nothing.** A program can write any `Host` and `Origin`. |

**Is it enough for Shut down and Capture? Yes, with one addition: the check that the connection comes from this computer.**

- **Against web sites, frames and plugin pages** it is enough: no message of theirs is taken.
- **Against another computer** `Host` and `Origin` are not enough, since a listed computer has the real page. So `control` messages are
  also refused by the connection's own address, which the system gives and no header can change (`QuietServer.names`, already there).
- **Against another program run by the player** no check would help. It can already end LeafPeek, open folders, read and delete captures
  and press keys. A secret would not stop it either: it could ask for the page and read the secret there.
- **Against another person's account on the same computer** there is a small gap, there today: that account can read the view and change
  settings. It would now also be able to stop LeafPeek, open LeafPeek's folders, logs and settings files on the player's screen, and add captures. It
  gets no picture and no file. Closing the gap means a secret in the address that `leafpeek run` prints, for the whole page and not only
  for these controls. That is left out (Assumptions, 3).

**Nothing may forward the page's connections on this computer.** A program here that passes on connections from elsewhere, such as a
proxy that gives a home page HTTPS, makes every computer at home look like this one. `docs/design.md` says so, for whoever builds one.

**What a capture can cost.** A capture from the page has a note of its own ("saved with Capture on LeafPeek's web page"), so that a
recording says where it came from. The limit counts captures with either note, and those with the old note as before. Captures over
`screenshots_kept` push out the oldest without a category. One at a time, never two at once,
is the only limit; a program that wanted them gone could delete them.

**The confirmation** guards against a slip, not an attack. It is part of the page, never the browser's own `confirm()`, which stops the
page. Focus moves to **Keep it running**, so pressing Enter twice does not shut down. Escape also keeps it running, and focus returns to
the first button. It does not time out.

### What the page shows after each

- **Capture, waiting**: "Capture in 4", and Capture becomes **Cancel capture**. The program counts, not the page, since browsers slow
  down pages that are out of sight.
- **Capture, done**: "saved capture-<day>-<time> in ~/LeafPeekData/recordings", until the next capture is asked for. The overlay's own
  captures show there too.
- **Capture, cancelled**: nothing, and not what an earlier capture did. An overlay's capture taken during the wait or later shows.
- **Capture, failed**: the reason, in the `bad` tone, such as "there is no picture of the game to save". An
  unexpected error says "The picture could not be captured; LeafPeek's log says why."
- **Opening**: nothing when it works, as the window that opens is the answer. A failure shows as a warning at the top of the page.
- **A refusal**, or no answer: its sentence beside the button.
- **Shut down**: first "LeafPeek is shutting down…", also while single tries fail. Then, once the connection's state is `lost` (10
  seconds with no answer), "LeafPeek was shut down. Start it again with leafpeek run, and this page comes back by itself.", in the
  `info` tone. Every open page that saw `stopping` says so, also after Ctrl+C. Without that, the page says "LeafPeek is not running…"
  as now.
- **On another computer**, the sentences say where to start it: "LeafPeek was shut down. Start it again with leafpeek browser-app on the
  computer it runs on, and this page comes back by itself." A lost connection there says "LeafPeek does not answer. If it is not running,
  start it with leafpeek browser-app on the computer it runs on.", since the network may be what failed.
- **The command named** in all of these is `started_with` from the last view, or `leafpeek run` when no view said.

The page that asked remembers it too, since LeafPeek can end before another view arrives. **A later view without `stopping` means that
LeafPeek was started again**, and the page forgets. A view that was already on its way when the answer came is not a later one: at most
one can be, as the page asks for one view at a time.

### Capture and reports from a page

The page cannot know what the player saw: the browser may cover the game, and the mouse is not on it.

- **Capture is still useful**, with a wait. Both systems picture the game's window alone, not the screen (`docs/design.md` 5.3 and 5.3a).
  On Windows a covered window is still seen whole (5.3a). For the Mac, what a capture shows of a window that is covered is not recorded
  anywhere, so the card promises nothing about it.
- **What shows only under the mouse**, such as an item's description, needs the wait. The card says: "Set a wait, go back to the game, and
  put the mouse on what the picture should show, such as an item's description."
- **Report an issue is still useful**, as it has never held a picture: it opens the issues page. The card asks for words, gives
  LeafPeek's version, offers the core's log, and warns: "A capture shows other players' names and chat. Do not attach a whole one."
  Where it offers the log, it also says: "The log can hold your character's name. Look through it before you attach it."
- **What a capture holds** is said on its own card: "The picture shows the whole game, with other players' names and chat, and stays on
  this computer."
- **A report with a picture and what was read from it** exists for developers only (the Development plugin's Report, on its page). It is
  not brought to players here.

The link carries no details of the player, opens in a new tab, and does not tell GitHub which page it came from.

### Look and keyboard

- Everything uses the parts the pages have: `lp-card` in the 12-column grid, `lp-button`, the settings field, the banner, tones with their
  marks from `look.json`. No new colour, size or corner; `look.json` does not change.
- Shut down uses the ordinary button. Its confirmation says what it does in words.
- Every control is a real button, link or field, reached by Tab in reading order, with the focus ring of the other pages.
- The capture's state and refusals are read out by screen readers (`role="status"`). The countdown is not read out each second.
- While the connection is lost or LeafPeek is stopping, every control that asks LeafPeek for something is disabled. The report's link,
  and Keep it running, which only closes the question, are not. No countdown shows then, since nothing says that it goes on.
- The sidebar's foot says "On another computer" when `here` is `false`; today it says "On this computer" there, which is wrong.

## Assumptions

The owner has not decided these. Each was chosen here and can be overruled.

1. **Shut down is refused from another computer at home**, though that player may well be the owner: they could not start it again.
2. **A page of its own for Controls**, not the sidebar's foot or the Overview: Capture and Shut down are rarely wanted, and Shut down
   should not be one slip away on every page.
3. **No secret in the page's address.** It would protect only against other accounts on the same computer, and the player would have to
   open the printed address each time, never a bookmark.
4. **Configure becomes Open settings file**, since the page itself is where settings are changed. It is still needed: the page tells the
   player to use the file for numbers it cannot hold.
5. **No Capture with `browser-app`**, for the reasons above.
6. **The confirmation has two buttons**, not the overlay's second click within 4 seconds, which is hard by keyboard.

## Acceptance criteria

"Served" means a `Host` with `PushInput`, served on a free port with `OwnControls` over a fake opener, a fake capture and a clock the test
moves. No test opens a real place.

**Safety**

1. Each message in "The message" is answered 403, and nothing is asked of `OwnControls`, when: `Origin` is missing, `null`, another site's,
   or this computer's at another port; or `Host` is another name, also when `Origin` matches it.
2. From a listed computer at the page's right address, each is answered 400 with the "another computer" sentence and does nothing, while a
   `turn` message is still answered 204.
3. Each wrong shape is answered 400 with "Not a message LeafPeek understands." and does nothing: an unknown `do` or `what`; a missing or
   extra key; `delay` of -1, 31, 1.5, `true` or `"5"`; an `owner` that is not text; `screenshots` with a plugin as owner.
   An `owner` that is not one of the host's names is answered 400 with "There is no plugin 'x'.", for `logs` and `configure`: `"x"`,
   `"../../../other"` (with that file there), `""` and `".."`. Nothing is opened. `logs.where` raises `ValueError` for a name that is not plain.
4. `Host.view()` has no `controls`, and `Host.send` raises `ValueError` for each message. `leafpeek host-process` answers one with `E` and
   goes on.
5. From a listed computer, `/view`'s `controls` has `here` false and the values of the "Elsewhere" column, and its text holds neither the
   data folder's path nor the home folder's.

**What each does**

6. `open` for `logs` and `configure`, for the core and a plugin, and for `screenshots`, gives the opener exactly the `Target` that
   `LocalTargets` gives for it, at the next step and not before. The same request twice before a step opens once.
7. A failure the opener reports is in `told` as a warning for 10 seconds and then gone.
8. `capture` with `delay` 0 captures at the next step. With 5, `left` counts from 5, and it captures once 5 seconds have passed and not
   before. A second `capture` meanwhile is refused; `cancel_capture` ends it and nothing is captured.
   The view's `capture` is then `null`, also when an earlier capture was saved.
9. With a real `Clips` holding one picture, `capture` goes from `saving` to `saved`, its text names the recording, and that recording is in
   the folder `captures_in` names. With no picture, the state is `failed` with "there is no picture of the game to save".
   After an unexpected error it is `failed` too, and another capture can be asked for.
10. `shut_down` ends `play` with and without the overlay, with exit code 0, and `Host.stop` is called once. `browser-app` ends the same way. In both, `stopping` is true
    when `Host.stop` is called, and the server still answers `/view` then.
11. `stopping` is true in the view as soon as the 204 is sent, and also once Ctrl+C or the overlay's Shut down ends the loop.
    From then on a `turn`, `click` or `setting` message is answered 400 with "LeafPeek is shutting down." and never reaches the host.
12. Each request taken is one line in the core's log.

**The page** (web tests with a fake connection)

13. With `controls`, the sidebar has Controls after Settings, at `#/controls`. Without it there is no entry, no file button, and
    `#/controls` shows the Overview.
14. Capture sends the delay its field shows, also when just typed. With 31 nothing is sent and the field says "Must be a whole number from
    0 to 30". While counting it shows "Capture in N" and Cancel capture, which sends `cancel_capture`.
15. `saved` shows the name and the folder; `failed` shows its text in the `bad` tone with its mark; a refusal shows its sentence.
16. Shut down LeafPeek sends nothing; it opens the confirmation with focus on Keep it running. That button and Escape close it, with focus
    back. Only Shut down sends `shut_down`, and the focus then goes to the card's sentence that LeafPeek is shutting down. The question names the command of `started_with`, and each setting in `unsaved` with its owner. No source under `web/` calls `alert`, `confirm` or `prompt`.
17. The sentences of "What the page shows after each" for Shut down show in order: for the page that asked, when no view ever said
    `stopping`; for another page that saw `stopping`; and neither shows once LeafPeek is back. "Was shut down" shows only when the connection is
    `lost`, not after one failed try. The command is `started_with`'s. A page that saw neither says "LeafPeek is
    not running. Start it with leafpeek run."
18. With `can` holding only `configure`, `logs` and `shut_down`, there is no Capture card. With `here` false, Controls shows the report card
    and one sentence, "LeafPeek runs on another computer. Its files and Shut down are there.", and the foot says "On another computer".
19. Each owner's form under Settings starts with Open settings file and Open log, which send `open` with that owner.
20. The report is a link to `report`, with `target="_blank"` and `rel="noopener noreferrer"`. An address that does not start with
    `https://` gives no link.
21. Tab reaches every control of the page and of the open confirmation in document order.
22. `controls` that is missing, of a wrong type, or holds wrong values never makes the reader throw; an unknown name in `can` offers
    nothing.

**Checks**

23. `tools/test.py`, `npm test`, `npm run check:next`, `leafpeek check-rules leafpeek/` and `tcw validate` pass, and
    `git diff main -- leafpeek/platform pyproject.toml package-lock.json` is empty.

Since 2026-12-26 (the joining with `main`, implement round 3) the field of criterion 14 begins with the wait last asked for, and typing in it saves nothing.

Today: criterion 4's first two halves already hold (`host.py:302-305`), and so does the 403 part of criterion 1. They are pinned so that
later work keeps them.

## Risks

- **A capture may be up to 10 seconds old.** When no pictures arrive, `Clips` still holds the last 10 seconds and saves the newest of
  those (`clips.py:35`, `:69`). It is so on the overlay too. The page's banner says that no pictures arrive.
- **Another program earlier on port 8770.** A tab of its page left open has the same address as LeafPeek's, so it could send messages, as
  it can today. It takes a program the player ran on this computer.
- **A tunnel or proxy the player sets up** makes a far computer's connection look like this computer's. Only the player can set one up;
  `docs/design.md` says that nothing of LeafPeek's may.
- **LeafPeek hangs while stopping.** The page goes on saying "LeafPeek is shutting down…", which is true. Ctrl+C in the console
  ends it: after Ctrl+C began the stop, the next one; after Shut down on the page or the overlay, the second, as the first is only noted.
- **The window opens behind the browser** on Windows, which may keep the browser in front. Checked in QA.
- **The built app is committed**, so work on another web item at the same time conflicts there. It is cured by rebuilding.

## QA plan

For the owner, on the Mac with the game open; steps 1 to 6 again on Windows with the Windows session. No account is needed.

1. **Look.** Start `leafpeek run` and open the page. Expected: Controls stands under Settings; the page looks like the others.
2. **Capture.** Let the browser cover part of the game and press Capture. Expected: "saved capture-…" with the folder; View screenshots
   opens that folder in front. Say whether the capture shows the whole game without the browser. Do it again with the browser over the
   whole game, and with the game in full screen. Not known for the Mac: what is found is written in `docs/design.md` 5.3.
3. **Capture after a wait.** Set 5, press Capture, go back to the game, and put the mouse on an item. Expected: the page counts down, and the capture shows the
   item's description. The field still says 5. Do it again and press Cancel capture: nothing is saved.
4. **Files.** Under Settings, press Open settings file and Open log for LeafPeek and for a plugin. Expected: the right file each time.
5. **Report.** Press Report an issue. Expected: the issues page opens in a new tab.
6. **Shut down.** Press Shut down LeafPeek, then Keep it running: nothing stops. Do it by keyboard alone, then shut down. Expected: the page
   says it was shut down and how to start it; the console's prompt is back. Start it again: the page comes back by itself.
7. **With `--overlay`**: shut down from the page. Expected: the drawings on the game go too.
8. **From another computer** (`browser-app --network`): open Controls there. Expected: only the report, a sentence saying where the rest is,
   and "On another computer" at the foot.
9. **`browser-app`**: shut it down from its page. Expected: the page names `leafpeek browser-app`, and the share goes on.

**For the owner to decide at qa:** whether Shut down should stay possible only from LeafPeek's own computer; and whether it is right that
from the game's PC, with LeafPeek on the Mac, only the report's link works.

Not tested: the hosted server, which has none of this, and another person's account on the same computer.
