# Spec: the overlay draws only what a fixed description allows

The lines named here are those of commit 2771acca5. File names of Rust code begin at `rust/`. "The kit's spec" is that of the item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`.

## Capability changes

Two records change: `apps/overlay` and `official-web-app/overlay`. Three things are new for a player:

- The overlay checks every drawing itself, and says so when it refuses one.
- A plugin that was loaded from a file is marked as such on the overlay.
- A plugin whose drawing is refused no longer takes the others' drawings with it.

Three words of the taxonomy change or are added: `overlay`, `ui-part`, and the new `drawing-description`.

## Problem

### The strict check runs in the wrong place

A plugin sends its drawing as JSON. The core checks it strictly: `Drawing::checked_for` (`host/src/plugins/drawing.rs:80`) with `types::ui::check`. It refuses every part, shape, word and field that it does not know, and counts what is drawn.

For a player in the browser the core runs in the page. So the overlay, the one program on their computer, relies on a check that was made elsewhere.

The overlay's own look at a view is `fits` (`server/src/page_link.rs:78`): the size and scale of the picture, and at most 200 plugins. A message has at most 1 MB (line 57).

After that the overlay reads leniently (`types/src/ui/read.rs`). It never fails, and passes over what it does not know. But it counts nothing: no number of shapes, letters or buttons is refused there.

### What already holds

These things are right today, and the design keeps them:

- **No code, address, file or picture** is among the fields of a part or a shape (`types/src/ui/check/words.rs:52`, `check/shapes.rs:12`).
- **What a plugin sends can only become a click.** The overlay makes `Action::Click` in two places from what a plugin drew (`overlay/src/pieces.rs:95`, `overlay/src/table.rs:159`). A click is sent back to the page and does nothing else (`host/src/screen/mod.rs:236`).
- **The overlay's buttons open one address** when it serves a page: LeafPeek's issues page, a fixed text in the program (`host/src/targets.rs:15` and 56). For Configure and Open logs it only shows a sentence. Besides, it opens the browser itself when it joins a page, at the address that the player typed.
- **A plugin's shapes lie below LeafPeek's own drawing.** The shapes come first, then the cards, the notices, the dock and the settings window (`host/src/screen/drawing.rs`, `Screen::shapes`).
- **The page lets through only** clicks, starting and stopping a plugin, and the text size (`web/library/src/overlay/less.ts`, `passed`).

### Special access

`Count::own` (`types/src/ui/check.rs:51`) lets only LeafPeek's own plugins say what a shape follows (`check/shapes.rs:68`). Such a shape moves with a row of a shop or with an item's description.

### Nobody can tell whose a drawing is

Each card has its plugin's title. A plugin chooses its title freely, so a card could be called "LeafPeek" or "Market Analyzer". Until now all plugins in a browser came with LeafPeek (`web/src/plugins.rs`). With the kit that ends.

## Goals

1. One written description of the elements, their fields and their limits, with a version number.
2. The types of the kit, the check in the core and the check in the overlay all come from it, or are tested against it.
3. The overlay refuses by itself what is not in the description, and has limits of its own.
4. Nothing that a page or a plugin sends can make the overlay open, write or start anything but what is listed in this spec.
5. A player can tell which plugin a card belongs to, and whether it came with LeafPeek.
6. No plugin of LeafPeek's own has special access to drawing.

## Non-goals

- **The overlay as a program of its own.** That is the browser-only item. The check here is written so that it can move there unchanged.
- **New elements.** The first version of the description holds what exists today.
- **How pages in the browser draw.** They keep their lenient reader (`web/library/src/read/`), which is tested with the same cases.
- **The handshake** between the overlay and the page (`page_link/handshake.rs`, `secrets.rs`). It stays as it is.
- **Stopping a dishonest page.** Whoever controls the page that the player joined can draw anything the description allows. The overlay makes sure that it is only a drawing.

## Design

### 1. The description is one file of data

**`rust/types/src/ui/elements.json`** says for each element: its name, its fields, what each field may hold, which are needed, its limits, and since which version it exists. It is plain JSON with a fixed form, which a person can read.

It also holds the lists of words (tones, marks, anchors and so on), the limits of a whole drawing, and the limits of a view (section 3).

LeafPeek already does this for its look: `look.json` is the one source, a command writes everything else, and a test fails when the two differ. The same way is taken here. The command is `leafpeek-dev elements`, and it writes:

| Written | For |
|---|---|
| The constants and tables in `types/src/ui/check/words.rs` | both checks |
| `elements.d.ts` in the kit's folder | the kit's types |
| The tables of parts, shapes and limits in `docs/plugins.md` | developers |

**The rules between fields stay code.** Examples are "a tone or a colour, never both" and "at most one figure in a value". A table that could say them would be a language of its own. Each such rule has a sentence in the description and at least one case that breaks it.

Rejected:

- **JSON Schema as the form.** It needs a package to check with, or a large part of one written by us. It cannot say the limits that count over a whole drawing.
- **The Rust types or the TypeScript types as the source.** The other side would then follow something that its own language cannot read.

### 2. One check, used twice

The core and the overlay use **the same Rust code**, `types::ui::check`. It is compiled into the page's program and into the overlay. So the two cannot differ by a mistake of translation. They can differ only by age, which section 5 covers.

The overlay asks for a little less than the core does:

- **Only the new forms.** Rows without a type, `box` and `text` are turned into new forms by the core. The overlay refuses them.
- **No `follows`.** The core puts such a shape in its place and takes the field away (`Drawing::in_place`). The overlay refuses it.
- **No parts for pages.** `web_panel`, `overview` and `data` are not sent to the overlay today, and are dropped unread if they come.

The kit has no check of its own. It gets the core's answer (the kit's spec, "When a drawing is refused"). A third check in JavaScript would have to be kept equal for no gain in safety.

### 3. What the overlay checks of a view

The check stands between the connection and everything else, in the place of `fits`. Nothing of a view is kept, logged or written before it has passed.

**The frame of the view.** The description lists each key that the overlay uses, and what it may hold: `picture`, `scale`, `share`, `before_play`, `status_bar`, `areas`, `minimap_right`, `minimap_bottom`, `notices`, `reading`, `now`, `icons`, `text_size`, `earlier`, `elements` and `plugins`. A key that is not listed is dropped unread, since a newer page may send more. A listed key with a wrong value refuses the view.

**Each plugin.** `name`, `title`, `short_title`, `on`, `problem`, `groups`, `explains`, `from` (section 6), `panel` and `shapes`.

- A name has 1 to 40 letters, of `a` to `z`, digits, `_` and `-`. It is a key in `overlay.json`, so it may be nothing else.
- Two plugins with one name refuse the view.

**A plugin's drawing is judged by itself.** When one is refused, its card shows one line instead: "This drawing was refused by the overlay". The other plugins are drawn. The log gets the place of the mistake and never the text, as in the core today.

**A refused view changes nothing.** The view before it stays until it is 5 seconds old, as today.

### 4. The overlay's own limits

| Limit | Value | Why |
|---|---|---|
| Bytes of a message | 1 MB, as today | |
| Plugins in a view | 50, today 200 | four come with LeafPeek; 50 leaves room |
| One plugin's drawing | the core's limits | the same code |
| All drawings together | 3,000 shapes, 3,000 entries of panels, 40,000 letters | see below |
| Buttons on the game | 30, as today | each is a window |
| Size of a label's letters | 40 times the interface's scale | the largest in our answer books is 32.8, at scale 2 |
| Texts of LeafPeek itself (notices, `now`, a problem) | 500 letters each, 50 of each kind | |
| Views taken | the newest one at each look; an older one that waits is dropped | |

**Beyond the limit for all together,** plugins are drawn in the order of the view as long as they fit. Those after that show the line "Not drawn: too much on the game at once". One greedy plugin can therefore push out others. The player sees which are left out and can stop the greedy one.

Our own plugins are far below all this. In the answer books the Market Analyzer draws at most 54 shapes, and the Debugger 25.

**Time.** The overlay checks a view on the thread that receives it, not on the one that draws. When checks take more than a fifth of the time over 5 seconds, the connection ends with a line in the log. A page that reads 5 pictures a second at the very most comes nowhere near that.

### 5. Versions

**`elements` is a whole number, 1 at first.** It rises when an element, a field or a word is added. Nothing is taken away or given another meaning without a new number of the connection (`LINK`, `page_link.rs`), which exists for that.

- **The overlay says its number** when a page has joined, as a new field of the message `joined`. An overlay that says none is one of 0.4, and gets what it gets today.
- **A newer page sends only what the older overlay knows.** The description says since when each thing exists, so the page's end leaves out newer fields, and puts the notice "Needs a newer overlay" in the place of a newer part.
- **An older page with a newer overlay** needs nothing.

So the overlay can refuse strictly, and a player with last month's overlay still sees everything else.

### 6. Whose drawing it is

**The core says where a plugin comes from.** The field `from` is `leafpeek` or `file`. A plugin cannot set it, since it is not among what a plugin sends.

**The overlay shows it on everything that has a name:**

- The title bar of a card from a file begins with a fixed sign, and its chip on the dock has the same sign.
- The settings window says "Loaded from a file" beside the plugin.
- The line about a plugin's problem names the plugin as the settings window does.

**A title cannot take a name that is taken.** The core refuses to load a plugin whose title, without regard to capitals, spaces and letters that look alike, is "LeafPeek" or that of a plugin that comes with it. One that takes the place of a built-in plugin gets that plugin's title from the core, with the sign.

**Shapes on the game have no name.** A label looks the same whoever drew it, and a sign on each would cover the game. So there are three other rules:

- Shapes are never clickable, and lie below everything of LeafPeek's own. This holds today and gets a test.
- With the settings window open at a plugin, only that plugin's shapes are drawn in full, and all others faintly. So the player can find out whose a label is.
- "Show on game" hides a plugin's shapes at once, as today.

**What this does not stop:** a plugin can draw labels and outlines that look like a card or a button of LeafPeek's, somewhere on the game. A press on it goes to the game. The sentence that the player reads when loading a file says so (the kit's spec).

### 7. What the overlay can do besides drawing

This is the whole list for an overlay that serves a page. The program has no other way.

| It does | Set off by | What a page or plugin can choose |
|---|---|---|
| Sends a click with the plugin's name and the element's id | a press on an element of a plugin | the id, at most 500 letters |
| Sends `started` for a plugin | Start or Stop in the settings window | nothing |
| Sends the text size | the player, and a new view | nothing |
| Opens LeafPeek's issues page | Report issue | nothing: the address is a fixed text |
| Opens the browser at the page to join, by the small file `overlay-join.html`, and keeps the key in `overlay-page.json` | the player's command | nothing: both come before the first view |
| Writes `overlay.json` | a drag, a fold, a choice | the plugins' names as keys, and `earlier` once |
| Writes its log | itself | nothing: no text of a view goes there |

**The type says it.** What is made from a plugin's drawing gets a type that has one kind of action, the click. The settings window's actions are made only by the overlay's own code. So a mistake there does not compile.

`earlier` lets a page set choices in `overlay.json` that the player never made, once, at first start. It stays limited to the text size, the delay, and what is shown, as today (`overlay/src/settings.rs`, `take_over`).

### 8. Following for every plugin

`Count::own` goes. Every plugin may say what a shape follows, with the same check. It gives no new knowledge: the core moves the shape, and the plugin is not told where it went. `docs/plugins.md` describes it.

### 9. The steps

1. **The description, and what is written from it.** No behaviour changes: every answer book and case stays the same.
2. **`follows` for all.** Small, and needed by the kit's first plugin that uses it.
3. **The overlay's check, its limits, `elements` in `joined`, and the page's end.** A person reviews this, since it changes `page_link.rs`.
4. **Whose drawing it is.**

None of them waits for the browser-only item. Step 3 changes files that the browser-only item will move into the overlay's own program, so the two should not be worked on at the same time. Step 4 has to be there before the official site lets anybody load a plugin.

## Acceptance criteria

1. A test runs `leafpeek-dev elements` and fails if any file it writes differs from the one in the repository.
2. For every element, field and word in the description there is at least one case in `tests/ui_parts/valid.json`. For every field and every limit there is one in `refused.json`. A test compares the lists and names what is missing.
3. The core's check gives for all cases of `valid.json` and `refused.json` the same answers as before step 1.
4. The overlay's check refuses each case of `refused.json`, and each old form, when it arrives in a view through a real connection on 127.0.0.1. After each one the view from before is still drawn, and a good view that follows is drawn.
5. A view with one refused drawing and two good ones shows both good ones, and the line about the refused one.
6. **Hostile messages:** a test sends through a real connection: half a JSON text, lists nested 10,000 deep, `1e999`, a text with half a letter, 1 MB of buttons, 51 plugins, two plugins with one name, a name with `../`, and 200,000 random changes of good views. The overlay goes on after every one that does not end the connection. No message makes it stop with an error of the program.
7. During the test of number 6 the stand-in that opens places, writes files and sends messages records nothing beyond the table of section 7.
8. The type of what an element of a plugin can do has one kind, the click. A test lists the kinds of that type without a catch-all, so that a second one stops the build until somebody looks at it.
9. Checking a view at every limit takes less than 50 ms on the Mac used for development, in a release build. The measured number is written into `docs/plugins.md`.
10. An overlay with the description's number 1 and a page with a made-up number 2 draw everything of number 1, and the notice in place of the new part.
11. A plugin from a file has the sign on its card, on its chip and in the settings window. One that comes with LeafPeek has none.
12. `grep` finds no `Count::own` and no `own` in `types/src/ui`.
13. A made-up plugin that is not LeafPeek's uses `follows`, and its shape moves with the row.

## Risks

- **The strict check refuses something that was drawn until now.** The lenient reader hid mistakes. Step 1 therefore runs the answer books of all four plugins through the overlay's check before step 3 turns it on.
- **A page and an overlay of different age.** The page's end has to leave out what is newer. Criterion 10 covers a made-up version, since there is no real one yet.
- **The limits for all plugins together are a choice, not a measurement.** They can be raised without a new version, since the overlay's answer to too much is a line and no error.
- **Letters that look alike.** The test for a title that is taken finds the common ones and not all of them. The sign is what counts.
- **The check uses Rust's own reading of JSON** (`types/src/json_reader.rs`). A fault there is a fault in the overlay. Criterion 6 aims at it.

## Open for the owner

1. **The sign for a plugin from a file.** Proposed: the word "file" in small letters before the title, in the look's quiet colour. A word needs no explanation, and a new picture would.
2. **Report issue for a plugin from a file.** Today every plugin's button opens LeafPeek's issues page. Proposed: for such a plugin the button is left out, since we cannot help, and an address given by the plugin would break the rule of section 7.
