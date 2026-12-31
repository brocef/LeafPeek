# Spec: the overlay draws only what a fixed description allows

The lines named here are those of commit 2771acca5. File names of Rust code begin at `rust/`. "The kit's spec" is that of the item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-that-other-developers-get-apart-from-the-core-and-not`.

"The browser-only item" is the one whose spec is `docs/work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer/spec/spec.md`.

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
| `web/library/src/overlay/elements.ts` | the page's end: as data, since which version each element, field and word exists, and what stands in for a newer part (section 5) |
| The tables of parts, shapes and limits in `docs/plugins.md` | developers |

**The rules between fields stay code.** Examples are "a tone or a colour, never both" and "at most one figure in a value". A table that could say them would be a language of its own. Each such rule has a sentence in the description and at least one case that breaks it.

Rejected:

- **JSON Schema as the form.** It needs a package to check with, or a large part of one written by us. It cannot say the limits that count over a whole drawing.
- **The Rust types or the TypeScript types as the source.** The other side would then follow something that its own language cannot read.

### 2. One check, used twice

The core and the overlay use **the same Rust code**, `types::ui::check`. It is compiled into the page's program and into the overlay. So the two cannot differ by a mistake of translation. They can differ only by age, which section 5 covers.

The overlay asks for a little less than the core does:

- **Only the new forms.** Rows without a type, `box` and `text` are turned into new forms by the core. The overlay refuses them.
- **But for a row without a type inside a `section` or a `detail`.** The core checks it and sends it as it came. The overlay draws one line in its place, as in 0.4.0, and keeps the rest of the drawing.
- **A row's `colour`, which only the core sends.** It stands in a row from before types whose colour is no tone's. The overlay takes it, checked as a colour. A plugin that sends it with a `type` is refused by the core, as today.
- **No `follows`.** The core puts such a shape in its place and takes the field away (`Drawing::in_place`). The overlay refuses it.
- **No parts for pages.** `web_panel`, `overview` and `data` are not sent to the overlay today, and are dropped unread if they come.

The kit has no check of its own. It gets the core's answer (the kit's spec, section 7). A third check in JavaScript would have to be kept equal for no gain in safety.

### 3. What the overlay checks of a view

The check stands between the connection and everything else, in the place of `fits`. Nothing of a view is kept, logged or written before it has passed.

**The frame of the view.** The description lists each key that the overlay uses, and what it may hold. Section 4 has them all. A key that is not listed is dropped unread, since a newer page may send more. `icons` is dropped too: with a page the overlay has no pictures of items (`pixels: None`, `leafpeek/src/elsewhere.rs:52`).

**Each plugin.** `name`, `title`, `short_title`, `on`, `problem`, `groups`, `from` (section 6), `panel` and `shapes`. `explains` is not used by the overlay, and is dropped unread like every key that is not listed.

- A name has 1 to 40 letters, of `a` to `z`, digits, `_` and `-`. It is a key in `overlay.json`, so it may be nothing else.
- Two plugins with one name refuse the view.

**Two kinds of refusal,** which must not be mixed up:

| | What is wrong | What happens |
|---|---|---|
| **A refused drawing** | only `panel` or `shapes` of one plugin | the view is taken. This plugin's card shows one line, "This drawing was refused by the overlay", and none of its shapes. All others are drawn from the new view |
| **A refused view** | whatever the tables of section 4 call "view refused": in the frame of the view, or in a plugin's fields beside its drawing | nothing of the view is taken. The view before it stays until it is 5 seconds old, as today (`leafpeek/src/elsewhere.rs:42`) |

**The log** gets the place of the mistake, and never a text of the view, as in the core today. Numbers may stand there once they have passed their limits: the overlay writes the size of the shared picture when it does not fit the game's window (`elsewhere.rs:169`), and that line stays.

### 4. The overlay's own limits

**For all together**

| Limit | Value | Beyond it |
|---|---|---|
| Bytes of a message | 1 MB, as today | the connection ends, as today |
| All drawings together | 3,000 shapes, 3,000 entries of panels, 40,000 letters | see below |
| Buttons on the game | 30, as today: each is a window | as today |
| Places remembered (`overlay/src/keep_out.rs`, `Steady`) | 200, since names that change with each view would pile up | a new name is passed over |
| Views taken | the newest one at each look | an older one that waits is dropped |

**Field by field: the view**

| Field | Least | Most | Beyond it, or of another kind |
|---|---|---|---|
| `plugins` | 0 | 50, today 200 | view refused |
| `elements` | 1 | the overlay's own number | view refused; missing: 1 |
| `picture` | 1 × 1 | 16,384 × 16,384, two whole numbers; or null | view refused |
| `scale` | 0.25 | 16 | view refused |
| `share` | | null, or `surface` with `window`, `monitor`, `browser` or `unknown` | view refused |
| `before_play` | | true or false | view refused; missing: false |
| `status_bar`, `minimap_right`, `minimap_bottom` | −32,768 | 32,768, or null | view refused |
| `areas`: how many | 0 | 100 | view refused |
| `areas`: a name | 1 letter | 40, of `a` to `z`, digits and `_` | view refused |
| `areas`: left and top | −32,768 | 32,768 | view refused |
| `areas`: width and height | 0 | 32,768 | view refused |
| `text_size` | 0.6 | 2.5, or null | view refused |
| `reading.state` | | `waiting`, `reading` or `no_picture` | view refused |
| `reading.reason` | 1 letter | 40, or null | view refused |
| `reading.per_second` | 0 | 1,000, or null | view refused |
| `reading.missed` | | true or false | view refused |
| `notices`: how many | 0 | 50 | the first 50 are taken |
| `notices`: `text` | 0 letters | 500 | cut there |
| `notices`: `tone` | | the look's tones | as a warning, as today |
| `now`: entries, and `unread` in each | 0 | 50 | the first 50 are taken |
| `now`: `short` | 0 letters | 500; `text` and `title` are not used, and dropped | cut there |
| `now`: `do` | | text, of which only is asked whether it is empty | counts as empty |
| `now`: `told_by` | 0 | 50, each with a plugin's name and `at`, which holds at most 1,500 numbers from 0 to 1,500 | that one is passed over |

**Field by field: a plugin, beside its drawing**

| Field | Least | Most | Beyond it, or of another kind |
|---|---|---|---|
| `name` | 1 letter | 40, of `a` to `z`, digits, `_` and `-`; not `core`, which is the core's own name among the settings | view refused |
| `title` | 1 letter | 40; not limited today, ours have at most 19 | view refused |
| `short_title` | 1 letter | 16, as today, or null | cut there, as today |
| `on` | | true or false | view refused |
| `from` | | `leafpeek` or `file` | view refused; missing: section 5 |
| `problem` | 0 letters | 500 | cut there |
| `groups`: how many | 0 | 8, as today (`host/src/settings/declare.rs:16`) | view refused |
| `groups`: `name` | 1 letter | 40, letters as in `name` | view refused |
| `groups`: `description` | 0 letters | 120, as today | view refused |
| `groups`: `shown` | | true or false | view refused |

**Field by field: `earlier`,** which is looked at until the player has made their own choice. A wrong entry is passed over and the rest taken, as today (`overlay/src/settings.rs:273`), since it comes from old settings files.

| Field | Least | Most |
|---|---|---|
| `core.text_size` | 0.6 | 2.5 |
| `core.capture_delay` | 0 | 30, whole |
| Plugins | | only those that the view lists |
| `shown`, and `show_` with a group's name | | true or false; a name has at most 40 letters, today 200 |
| All choices together | 0 | 1,000, as today |

**In a drawing** the core's limits hold, by the same code, and one is new: a label's letters are 4 pixels of the picture high at least, and 40 times `scale` at most. The answer books have 5 to 32.8. Today 0 and numbers below it pass (`types/src/ui/check/shapes.rs:94`). A smaller one refuses the drawing. A larger one is drawn at the largest size, since a drawing made just before the scale changes would else vanish for a moment.

**Texts that LeafPeek itself wrote are cut and not refused,** because a long message of an error must not take away everything on the game.

**The 40,000 letters** count what stands in panels and shapes. Titles, groups, notices and names have the limits of their own above, and do not count there.

**The core has the same limits** for the names of plugins, titles, groups and the least size of a label, when it loads a plugin or checks its drawing. So a plugin's author learns of them there, and no view is refused because of one plugin's long title.

**Beyond the limit for all together,** plugins are drawn in the order of the view as long as they fit. Those after that show the line "Not drawn: too much on the game at once". One greedy plugin can therefore push out others. The player sees which are left out and can stop the greedy one. Parts and shapes of a hidden group count too.

Our own plugins are far below all this. In the answer books the Market Analyzer draws at most 54 shapes, and the Debugger 25.

**Time.** The overlay checks a view on the thread that receives it, not on the one that draws. When checks take more than a fifth of the time over 5 seconds, the connection ends with a line in the log. A page that reads 5 pictures a second at the very most comes nowhere near that.

### 5. Versions

**`elements` is a whole number, 1 at first.** It rises when an element, a field or a word is added. Nothing is taken away or given another meaning without a new number of the connection (`LINK`, `page_link.rs`), which exists for that.

- **The overlay says its number** when a page has joined, as a new field of the message `joined`. An overlay that says none is one of 0.4, and gets what it gets today.
- **The page says its number** in each view, as `elements`.
- **A newer page sends only what the older overlay knows.** The code for that is a new file, `web/library/src/overlay/older.ts`, which `viewMessage` in `less.ts` calls with the number from `joined`. It reads the written `elements.ts`, leaves out newer shapes and those newer fields and words that the description calls harmless, and puts the notice "Needs a newer overlay" in the place of a newer part, and of a part that could say something wrong without what is newer in it. It knows no element by name, so a new one needs no change there.

**With version 0.4.0, in both directions:**

| | What is missing | What it means |
|---|---|---|
| A page of 0.4.0, the new overlay | `elements` in the view | version 1 |
| | `from` of a plugin | `leafpeek`: a page of 0.4.0 has only LeafPeek's own plugins |
| The new page, an overlay of 0.4.0 | `elements` in `joined` | the page sends version 1, and **no plugin from a file** |

**Why no plugin from a file goes to an overlay of 0.4.0.** It passes over `from`, as over every key that it does not know. A stand-in would look there like the plugin that it stands in for, title and all. So `viewMessage` leaves out the whole entry of such a plugin, and what `now` says of it. The page tells the player: "The overlay on your computer is too old to show plugins from files. Get the new one." The plugin runs on, and the page shows it.

A page that says its number and leaves out `from` has its view refused. So a page that is newer cannot forget the sign unseen.

**Version 1 holds everything that a view of 0.4.0 can hold** from LeafPeek's own plugins. The core there already turns old forms into new ones. This is tested with recorded views and not only assumed (criteria 14 and 15).

So the overlay can refuse strictly, and a player with last month's overlay still sees everything else.

### 6. Whose drawing it is

**The core says where a plugin comes from.** The field `from` is `leafpeek` or `file`. A plugin cannot set it, since it is not among what a plugin sends.

**The overlay shows it on everything that has a name:**

- The title bar of a card from a file begins with a fixed sign: the word "file" in small letters, in the look's quiet colour. Its chip on the dock has the same.
- The settings window says "Loaded from a file" beside the plugin.
- The line about a plugin's problem names the plugin as the settings window does.
- It has no button "Report issue". LeafPeek cannot help there, and an address from the plugin would break the rule of section 7.

**A title cannot take a name that is taken.** The core refuses to load a plugin whose title, without regard to capitals and spaces, is "LeafPeek" or that of a plugin that comes with it. One that takes the place of a built-in plugin gets that plugin's title from the core, with the sign. Letters that only look alike are not compared: no list of them is complete, and the sign tells the two apart.

**Shapes on the game have no name.** A label looks the same whoever drew it, and a sign on each would cover the game. So there are two other rules:

- Shapes are never clickable, and lie below everything of LeafPeek's own. This holds today and gets a test.
- "Show on game" hides a plugin's shapes at once, as today. So a player finds out whose a label is by switching plugins off one after the other.

**What this does not stop:** a plugin can draw labels and outlines that look like a card or a button of LeafPeek's, somewhere on the game. A press on it goes to the game. The sentence that the player reads when loading a file says so (the kit's spec).

### 7. What the overlay can do besides drawing

This is the whole list for an overlay that serves a page. The program has no other way.

| It does | Set off by | What a page or plugin can choose |
|---|---|---|
| Sends a click with the plugin's name and the element's id | a press on an element of a plugin | the id, at most 500 letters |
| Sends `started` for a plugin | Start or Stop in the settings window | nothing |
| Sends the text size | the player, and a new view | nothing |
| Opens LeafPeek's issues page | Report issue, of LeafPeek and its own plugins | nothing: the address is a fixed text |
| Opens the browser at the page to join, by the small file `overlay-join.html`, and keeps the key in `overlay-page.json` | the player's command | nothing: both come before the first view |
| Writes `overlay.json` | a drag, a fold, a choice | the plugins' names as keys, and `earlier` once |
| Writes its log | itself | no text; the size of the shared picture, as two numbers within their limits |

**The type says it.** What is made from a plugin's drawing gets a type that has one kind of action, the click. The settings window's actions are made only by the overlay's own code. So a mistake there does not compile.

`earlier` lets a page set choices in `overlay.json` that the player never made, once, at first start. It stays limited to the text size, the delay, and what is shown, as today (`overlay/src/settings.rs`, `take_over`).

### 8. Following for every plugin

`Count::own` goes. Every plugin may say what a shape follows, with the same check. It gives no new knowledge: the core moves the shape, and the plugin is not told where it went. `docs/plugins.md` describes it.

### 9. The steps

1. **The description, and what is written from it.** No behaviour changes: every answer book and case stays the same.
2. **`follows` for all.** Small, and needed by the kit's first plugin that uses it.
3. **The overlay's check, its limits, `elements` in `joined`, and the page's end.** A person reviews this, since it changes `page_link.rs`.
4. **Whose drawing it is.**

**Steps 1 and 2 wait for nothing.** Steps 3 and 4 wait for step 4 of the browser-only item, which makes the overlay a program of its own. Its spec says the same from its side (section 10, "The two neighbours"). Before that it moves the files that steps 3 and 4 change:

| Named here | After the browser-only item |
|---|---|
| `server/src/page_link.rs` | `rust/link` |
| `host/src/screen/` | `rust/screen` |
| `host/src/targets.rs`, for a page | one small function in `rust/overlay-program` |
| `leafpeek/src/elsewhere.rs`, for a page | `rust/overlay-program` |

`types` and `overlay` stay where they are and are on that program's list of packages. So the check adds no package to it.

**Step 4 makes the field `from`** out of what the core knows today, and needs nothing of the kit. It has to be there before anybody can load a plugin from a file.

## Acceptance criteria

1. A test runs `leafpeek-dev elements` and fails if any file it writes differs from the one in the repository.
2. For every element, field and word in the description there is at least one case in `tests/ui_parts/valid.json`. For every field and every limit there is one in `refused.json`. A test compares the lists and names what is missing.
3. The core's check gives for all cases of `valid.json` and `refused.json` the same answers as before step 1.
4. **A refused view:** each fault in the frame of a view or beside a plugin's drawing, one for each line of section 4's tables that refuses a view, arrives through a real connection on 127.0.0.1. After each one the view from before is still drawn, and a good view that follows is drawn.
5. **A refused drawing:** each case of `refused.json`, and each old form, arrives as the drawing of one plugin beside two good ones, in a view that is new for all three. The two good ones are drawn from the new view, and the third has the line about the refusal and no shapes.
   **At the edges:** for every line of the tables a test makes four views from `elements.json`: with the least, with the most, and with one step beyond each. What happens is what the table says. A new line gets its four cases without anybody writing them.
6. **Hostile messages:** a test sends through a real connection: half a JSON text, lists nested 10,000 deep, `1e999`, a text with half a letter, 1 MB of buttons, 51 plugins, two plugins with one name, a name with `../`, a title of 41 letters, 101 areas, new names of areas in each of 10,000 views, and 200,000 random changes of good views. The overlay goes on after every one that does not end the connection. No message makes it stop with an error of the program. Its memory at the end is at most 50 MB above that at the beginning.
7. During the test of number 6 the stand-in that opens places, writes files and sends messages records nothing beyond the table of section 7.
8. The type of what an element of a plugin can do has one kind, the click. A test lists the kinds of that type without a catch-all, so that a second one stops the build until somebody looks at it.
9. Checking a view at every limit takes less than 50 ms on the Mac used for development, in a release build. The measured number is written into `docs/plugins.md`.
10. An overlay with the description's number 1 and a page with a made-up number 2 draw everything of number 1, and the notice in place of the new part.
11. A plugin from a file has the word "file" on its card and on its chip, "Loaded from a file" in the settings window, and no Report issue. One that comes with LeafPeek has none of the words, and has the button.
12. `grep` finds no `Count::own` and no `own` in `types/src/ui`.
13. A made-up plugin that is not LeafPeek's uses `follows`, and its shape moves with the row.
14. **A page of 0.4.0:** views recorded from the released version 0.4.0, with all four plugins on, a player's shop, an NPC's shop, the inventory and a description, give the same drawing in the new overlay as in the one before step 3.
15. **An overlay of 0.4.0:** the new page's messages for the same pictures give the same drawing in the released overlay's code as its own page's did.
16. **A plugin from a file and the real overlay of 0.4.0:** the released program joins the new page, on which a stand-in for the Market Analyzer runs. The messages that it gets hold neither the stand-in's name nor its title or drawing, it draws the other plugins, and the page shows the sentence about the old overlay. With the new overlay the stand-in is drawn, with "file". A view with `elements` and without `from` is refused. One without both is drawn, with no sign.
17. A made-up version 2 of `elements.json` with a new part, field and word changes what `older.ts` leaves out, without a change to that file.

## Risks

- **The strict check refuses something that was drawn until now.** The lenient reader hid mistakes. Step 1 therefore runs the answer books of all four plugins through the overlay's check before step 3 turns it on.
- **A page and an overlay of different age.** The page's end has to leave out what is newer. Criterion 10 covers a made-up version, since there is no real one yet.
- **The limits for all plugins together are a choice, not a measurement.** They can be raised without a new version, since the overlay's answer to too much is a line and no error.
- **A title that only looks like one of ours** is not refused. The sign is what tells them apart.
- **The recorded views of 0.4.0** have to be made before the code changes, with made-up names of players.
- **The check uses Rust's own reading of JSON** (`types/src/json_reader.rs`). A fault there is a fault in the overlay. Criterion 6 aims at it.

## Decided since the first version

The sign is the word "file". A plugin from a file has no Report issue. Similar letters are not compared, and other plugins' shapes are not drawn faintly. Nothing is open for the owner here.
