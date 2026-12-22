# Item icons beside names in tables, fetched when first shown

Tables show an item's name with its icon beside it, on the web page and on the overlay. LeafPeek downloads an icon from OSMS Data
Explorer when it is first shown and keeps it (the owner's decision of 2026-12-22, after OSMS's maker allowed it; comments of that day).

- This replaces the earlier plan, which shipped all icons in one packed file. That file never goes to `main`.
- The sibling item `2026-12-22-fetch-item-icons-from-osms-when-first-needed-…` **is done here**. It needs no work of its own.

An **item icon** is OSMS's picture of an item. An **item picture** (`docs/items.md`) is a slot cut from a recording, used to recognise
items. This item does not touch those.

## Capability changes

- New: `host/item-icons`: a player sees icons, fetched when first shown and kept, and can turn them off.
- Changed: `apps/displays` (the view and the message), `apps/overlay` and `tools/plugins-web-page` (tables show icons).
- New term: `item-icon`.

## Problem

- A table cell cannot say "this is an item" (`leafpeek/host/ui_parts.py`, `VALUE_FIELDS`), so no display can put a picture beside it. The
  Market Analyzer's page as UI parts, the item after this one, needs it.
- LeafPeek may not fetch the icons today: design section 2 says that it "contacts no internet service on its own", and section 11 that it
  "never fetches anything while running".

**Measured, 2026-12-22**

| | |
|---|---|
| Items in `items.json`, and those with an icon at OSMS | 5,386, all |
| Largest icon | 46 pixels wide, 48 high; the largest file as served, 3,646 bytes |
| All icons written again as PNG | 5.6 MB; 22 MB on a disk that gives each file 4 KB |
| Names with several IDs | 115; for 56 of them (132 IDs) every ID has the same picture |
| A missing icon | OSMS answers 404 |

**OSMS's ETag** (the mark a server gives a file's version) is the publication's time and the file's size: `"6b242248-3d7"` is
2026-12-17 17:56:24 and 983 bytes. So it probably changes with every publication, not only with the icon.

## Goals

1. A plugin names an item on a table cell, and both displays show its icon beside the text.
2. Only icons that a display shows are downloaded, each from one fixed address, by one part of LeafPeek.
3. Reading, drawing and answering never wait for a download, and nothing on a page moves when an icon arrives.
4. A wrong picture is never shown.
5. A player can turn it off, and is told what OSMS can see.

## Non-goals

- Icons outside tables, and pictures of monsters, maps or anything else.
- Pictures or addresses that a plugin brings itself.
- The Market Analyzer's old `web/index.html`, which is about to be deleted.
- Icons on a LeafPeek server (below: what its own items must do).
- Naming inventory items by their icon (`2026-12-06-name-every-inventory-item-by-its-picture-…`). With no icons shipped, that item has to
  find its own way to get them.

## Design

### The protocol

A value in a table's cell gets one optional field, **`item`**: the game's ID (a whole number from 1) or the item's exact name. In the kit:
`Cell("Red Potion", item="Red Potion")`.

- **The host turns it into an ID,** or leaves it out when no picture is certain. A display needs no table of names.
- **Refused:** an `item` that is neither a whole number from 1 nor a text, one outside a table's cell, and one beside neither a `text` nor
  a `button`.
- **An item LeafPeek does not know is no error.** The text shows alone.
- **No file and no address.** A plugin can only name an item.

| What the plugin sends | What shows |
|---|---|
| an ID in `items.json` | that icon |
| a name of one item | its icon |
| a name of several IDs that all have the same picture (both Red Potions) | that picture, under the lowest ID |
| a name of several IDs whose pictures differ (Leaf), or an unknown ID or name | the name alone |

**The view gets one new key, `icons`:** `{"2000000": "3f9a01bc"}`, for each item in the view whose icon is ready, with the first 8 hex digits
of the sha256 of the picture. It is `null` when icons are off or this host has none.

**One new display message:** `{"type": "icons", "ids": [2000000, …]}`, 1 to 500 IDs: "I show these and have no icon for them." A host
without icons takes it and does nothing.

### Shared names

No rule in LeafPeek's tables tells the 56 names: the mark `one_item` covers only 14 of them, and of 97 names whose IDs share a
sub-category only 48 have one picture. So LeafPeek ships a **small generated table**, `leafpeek/tables/shared-icons.json` (under 5 KB): each
such name with its IDs.

- `leafpeek tables icons`, run by a developer after `tables update`, makes it. It copies only the file list of OSMS's public
  repository with Git, and compares the files' hashes. **No picture is downloaded.** (Tried on the copy of 2026-12-22: the hashes give
  the same 56 names as comparing the pictures.)
- A name is used only when the table lists every ID that `items.json` has for it. An older table can therefore hide an icon, never show
  a wrong one.

### Who fetches

**One new object in the host's process, `ItemIcons` (`leafpeek/host/item_icons.py`).** `leafpeek run` and `leafpeek browser-app` make one and
give it to their `Host`. No plugin, page, overlay or canvas fetches.

1. A display draws a table and finds an `item` whose ID is not in the view's `icons`. It sends that ID in an `icons` message, and again
   after a minute if it is still missing.
2. The host passes the IDs to `ItemIcons`, which puts those in `items.json` in a queue and returns at once.
3. One thread looks in the folder, and two others see to the downloads of what is not there, so at most 2 run at once and a kept icon never waits for
   the network. The threads start with the first ID asked for. Each download runs in a short-lived thread of its own, which can be left alone (below).
4. When the icon is ready, the next view names it, and the display draws it.

- **Only what is shown:** the page sends the IDs of rows it draws, the overlay those of rows it lays out. A page of a table that nobody opens
  is not fetched, nor what is in a folded section or a row's closed detail.
- **Nothing waits:** a view and the page's request for an icon only look in memory, never on the disk or the network.
- **A request for an icon never starts a download.** Only the message does, and `/send` already refuses other web sites. Otherwise any site open
  in the player's browser could make LeafPeek ask OSMS.
- **Why the page does not wait in its request:** a browser opens only a few connections to one address, so waiting pictures could hold up
  the view itself.

### What may be fetched

| | |
|---|---|
| Address | `https://osmsdataexplorer.com/data/current/images/items/<ID in 8 digits>.png`, a constant with only the ID put in |
| ID | one in `items.json` |
| Redirect | never followed; counts as a failure |
| Time | 5 seconds without anything arriving, 10 seconds for a whole download, whatever the other side does |
| Size | 64 KB; 128 pixels on a side, read from the file's head before it is unpacked |
| Sent | `User-Agent: LeafPeek` and `Accept: image/png`; no cookie, no version, nothing of the player |

**How the 10 seconds are kept.** Before every wait for the other side, the wait is made no longer than what is left: for a connection to each address of the
name, a proxy's answer, the certificate exchange, and each part of the head, the picture and what follows it. So the connection is closed at the limit
by the thread that uses it, without a timer.

- **Looking up the site's name cannot be ended,** by this or by a timer that shuts the connection: there is no connection yet, and the system does it.
  The download counts as failed at the limit all the same, and the others go on. The thread that hangs is left alone until the system answers;
  it then makes no connection.
- After such a failure the pause applies, so about 7 threads can be left in the first hour and one in each later hour, and only if the system
  never answers.

- **What arrives is a stranger's file.** It must be a whole PNG with correct check sums, 8 bits a channel, in full colour, without a palette and not
  interlaced (all 6,660 icons of 2026-12-22 are so), and must unpack to exactly the size its head says. Only the blocks that
  hold the picture are given to OpenCV; text, colour profiles and animation are dropped before. Then its pixels are written as a new PNG, and
  only that is kept or given out.
- **The download uses Python's standard library** (`urllib`), with certificates checked and the system's proxy used if one is set. Pictures are read and
  written with OpenCV, which LeafPeek already needs. No new package.

### Keeping

- **Where:** `item-icons/<ID>.png` in the data folder, the same folder for `run` and `browser-app`.
- **Two LeafPeeks at once:** each writes a file of its own name beside the place and moves it in with `os.replace`. If Windows refuses because the
  other has it open, the icon is used from memory. Both may download the same icon; that is harmless.
- **A kept file is checked like a downloaded one.** One that fails is fetched again.
- **A changed icon:** a copy older than 30 days when LeafPeek first reads it from the folder is shown as it is, and downloaded again in the background. Not by ETag:
  it would mostly say "changed", and an icon is about 1 KB. A new picture has a new hash, so the page asks for a new address.
- **How big:** at most one file for each item in `items.json`: about 6 MB, or 22 MB on the disk. Nothing has to be deleted.
- **A half-written file** that a crash left is removed when LeafPeek next reads the folder, once it is an hour old. A newer one may be another LeafPeek's.
- A folder that cannot be written is said once in the log; icons then stay in memory until LeafPeek ends.

**When it does not work**

| What happened | What LeafPeek does |
|---|---|
| no network, time over, a connection that ends early, a redirect, any status but 200 and 404 | pauses all downloads: 1 minute, doubling to 1 hour, and then one is tried alone; the ID goes to the end of the queue |
| a picture that fails the check | the same pause, and this ID is not asked for again until LeafPeek starts again |
| 404 | this ID is not asked for again until LeafPeek starts again; no pause |

A success ends the doubling. The pause is a wait for its end or for LeafPeek stopping, whichever is first. The log gets one line when
downloads begin to fail and one when they work again. It names the kind of error, never a text that a server or a proxy sent; for a certificate that
is not accepted it gives OpenSSL's reason.

### Off and offline

- **The setting is `item_icons`, a core setting, on at first,** in `leafpeek/host/settings.yaml`. So it is on the page's Settings and in `settings/core.yaml`,
  like the others. No command-line option: nothing is fetched before a table with items is shown, so a player can turn it off first.
- **Its description** (200 letters, the most allowed): "Whether tables show item icons. Each is downloaded from osmsdataexplorer.com when first
  shown; that site then sees your internet address and which icons were asked for. Off: names alone, no downloads."
- **Off:** `icons` is `null`, tables look as without items, the queue is emptied, and the page's addresses for icons give 404. Kept files stay. It applies
  at once. A display asks again once `icons` is `null` no longer, since the host has forgotten what was asked for. Off and on between two views goes
  unseen by the page; it asks again within two minutes.
- **Offline:** kept icons show; for the others the place beside the name stays empty.
- A host without `ItemIcons` (`leafpeek host-process`, a program's own `Host`) does not have the setting.

**In tests nothing is fetched.** Today nothing refuses it: the guard in `tests/conftest.py` (`_audit`) covers only files. It gets the network's
events (`socket.getaddrinfo`, `socket.connect`, and the few others that look up or send), and refuses any address but this computer's own. (A UDP socket's `connect`, as in
`quiet_server.network_address`, sends nothing and stays allowed.) For programs that tests start, `http_proxy` and `https_proxy` are set to a closed port
on this computer, except for this computer's own addresses; tried, `urllib` then fails at once. The guard's docstring names what it does not refuse.

### How it looks

| | Web page | Overlay |
|---|---|---|
| The icon's square place | 36 pixels | 20 interface pixels at 100% text size, growing with it |
| The icon in it | its own size, sharp pixels, centred; one larger than the place is made to fit | made smaller to fit, centred; never larger than the game draws it |
| A row's height | 45 instead of 29 | 20 instead of 16 (a row that can be clicked is 20 already) |

- **Nothing jumps:** while `icons` is not `null`, a column with an item keeps the place in every row, so an icon only fills an empty place.
- A column without items looks as today.
- **On the overlay,** a table of so many columns that the places would push the last one out of the card shows names alone, and asks for nothing.
- A mark, the cell's or the row's, stands between the icon and the name. The column titles are drawn as today, so the sign of a toned table without a
  title stands before the first one, above the icons.
- On the web page, the row's other cells stand at the middle of the icon, and the cell's hint shows over the icon too.
- A screen reader says the name once: the picture has an empty description.

### The web page

- `web_page.py` answers `/item-icons/<ID>-<hash>.png` from memory when the hash is the kept picture's, and 404 for anything else. The browser may
  keep it for good, since a changed picture has another address. The page's own rule (`img-src 'self'`, `web_page.py:21`) already allows it.
- **Another web site cannot learn which icons are kept:** a request marked by the browser as from another site or another page of this computer
  (`Sec-Fetch-Site` anything but `same-origin` and `none`) gets 404, and
  every answer carries `Cross-Origin-Resource-Policy: same-origin`.
- The credit at the foot of Settings is there when the host has the setting `item_icons` or gives icons, and not on a host without them.
- When the page loses LeafPeek and finds it again, it sends the IDs it still lacks once more.
- **An ID still missing is sent again after a minute,** since a message can be lost. A view that comes then does it, and one timer for the whole page does when no view changes.
  So each is sent at most once a minute. The host answers one without an icon (404) from memory and does not ask the site.

### The overlay, and the change in `leafpeek/platform/`

The overlay draws boxes, lines, text and surfaces, not pictures (`platform/mac/overlay.py:161`, `platform/win/drawing.py:523`). One change on each system
is needed, **in commits of their own, for the owner's review:**

- a new shape, `Picture`, in `leafpeek/overlay.py` (outside the platform layer): a place, a size, the pixels, an opacity. A plugin cannot send one.
- Mac: a function that draws those pixels (about 25 lines). Windows: one that lays them on the bitmap, and its rectangle in `bounds` (about 35).
- Neither fetches, reads the game, makes a window or adds a package.
- `Picture` works out its own pixels for a size on the screen (`Picture.at`), outside the platform layer, so both systems show the same picture.
- The overlay asks again after a minute for what is still missing, as the page does. `leafpeek overlay` gets no pixels: names show alone there.

**The web page goes first.** Until these commits are merged, the overlay shows names alone and asks for no icon.

### A LeafPeek server with many users

- A player's `leafpeek host-process` opens no port and may have no network (the server's spec, criterion 21). It has no `ItemIcons`: it
  sends each cell's `item`, `icons` is `null`, and names show alone. Nothing breaks before the server does its part.
- **What the server's parts must do** to show icons: keep one `ItemIcons` for all players in one part that has a network (the class needs no
  `Host`); take the `icons` message from players' pages itself; put `icons` into the views it passes on; answer
  `/item-icons/…` for signed-in players; and count that message in its limits. OSMS then sees only the server's address. This belongs to
  the server's part 4 or a part of its own, not here.

### The rules it changes

**`docs/design.md` section 2.** The sentence "The framework never chooses a destination itself and contacts no internet service on its own." ends
instead with "…on its own, with one exception, item icons (below)." After "Sending pictures and results elsewhere", a new paragraph:

> **The one exception: item icons** (decided by the owner, 2026-12-22; OSMS Data Explorer's maker allowed it). While the setting `item_icons`
> is on, as it is at first, LeafPeek's host may download the icon of an item that a table shows, keep it, and renew it after 30 days. It asks only
> `https://osmsdataexplorer.com/data/current/images/items/<the item's ID in 8 digits>.png`, only for IDs in LeafPeek's own item table, and sends
> nothing about the player or the game. That site can see the internet address that asks and which icons it asks for. What arrives is checked and
> written again before use. Any other address or use needs a new decision by the owner.

**Section 11.** "The framework never fetches anything while running." becomes "The framework fetches nothing while running but item icons
(section 2)." And a new entry in its list:

> **Item icons** are not a table and do not ship with LeafPeek (decided 2026-12-22). They are the game's artwork, © Nexon, fetched when
> first shown. The rule against tables that grow as things are seen holds: no name, reading or price depends on an icon, and an item
> without one shows its name. `leafpeek/tables/shared-icons.json` ships, and says only which shared names have one picture.

**`README.md`,** a new section, "What LeafPeek contacts":

> LeafPeek itself contacts one web site while it runs: osmsdataexplorer.com, for the icons of items that its tables show. It downloads an icon when it is first
> shown, keeps it, and may renew it after 30 days. That site can see your internet address and which icons were asked for. LeafPeek sends it
> nothing else: no picture of your game, no character name, nothing it has read. To stop this, turn off `item_icons` under Settings; tables then
> show names alone. The `leafpeek tables` commands, for developers, also download files.

`docs/game-data.md`'s "LeafPeek never fetches anything while it reads the game" and the same words in `leafpeek/tools/tables.py` change with it.

### The credit

**"Item icons: the game's artwork, © Nexon."** It stands in the README's Credits, `docs/game-data.md`, and at the foot of LeafPeek's own Settings
on the page. OSMS and its maker are not credited for the icons, as the maker asks. `docs/game-data.md` says, as a fact, which address they come from.
OSMS keeps its CC BY 4.0 credit for the data, which says that it does not cover the icons.

## Acceptance criteria

Tests use a small server on this computer in place of OSMS, never OSMS itself.

1. **No picture in history:** `git log origin/main..item-icons -- leafpeek/tables/item-icons.zip` prints nothing, and no commit of the branch
   adds an OSMS icon.
2. **IDs:** the view gives `2000000` for `2000000`, the lowest ID for `"Red Potion"`, and no `item` for `"Leaf"`, `"No such item"`, `999999999` and
   `"https://example.com/a.png"`; none is refused.
3. **Refusals** name the cell: `item` of `true`, `1.5`, `0`, `[]` or `null`; `item` in a stat or in pairs; `item` beside only a price.
4. **Shared names:** a name in `shared-icons.json` to which `items.json` has since added an ID gives no `item`. `leafpeek tables icons`, run on a test's
   repository, lists exactly the names whose files are the same, and copies no picture's content.
5. **Only what is shown:** with a view of two tables of which the page draws one, only that one's IDs reach the test server. A `GET` of any
   `/item-icons/` address causes no request to it.
6. **Nothing waits:** while the test server holds every answer back, `/view`, `/send` and `/item-icons/…` answer, the host's step runs, and
   `Host.stop` returns; the test lets the server go only afterwards.
7. **The address:** the constant begins with `https://osmsdataexplorer.com/`. An ID not in `items.json` causes no request. A redirect, to any host, causes
   no second request.
8. **Bad files are neither kept nor given out:** text, a cut-short PNG, one wrong byte, 129 pixels wide, 16 bits a channel, 64 KB and one byte
   more, and an answer that goes on past the time limit. **A download ends within its limit** when the head, the headers, a proxy's answer, the certificate
   exchange, the picture or what follows it is slow or never ends. A name whose look-up hangs does not stop the other downloads.
9. **A good file** is kept with the same visible pixels and with none of the original's text blocks.
10. **At most 2** requests are open at once, with 20 IDs asked for.
11. **No hammering,** with a clock the test moves: after a failure no request comes for 1 minute, then one, then none for 2 minutes, and never
    more than 1 hour. After a 404 that ID is never asked for again, and others are. 50 failures give one log line,
    with nothing in it that a server or a proxy sent.
12. **Keeping:** a second start shows a kept icon with no request. A copy 31 days old is given at once and requested once. A damaged one is
    requested again. Two `ItemIcons` on one folder, writing the same ID at once, leave one whole file. A half-written file of a crash is removed.
13. **Off:** `icons` is `null`, a waiting queue causes no request, and the page's table is the same as without `item`. On again, icons come without a restart.
14. **Tests cannot reach the internet:** a test that connects to an address outside this computer fails, and so does looking one up; a program
    that a test starts cannot download over http or https, and can ask a server on this computer.
15. **The page:** an item cell has a 36-pixel place before and after its icon arrives, and the row's height is the same. The `img` has an empty
    `alt`, and the address with the hash. After the connection is lost and found, missing IDs are sent again; otherwise each is sent
    at most once a minute while it is missing, also when no view changes.
16. **The page's address:** the right hash gives 200 and `image/png`; a wrong hash, an unknown ID, `/item-icons/../look.json` and
    `/item-icons/%32000000-….png` give 404; so does a request with `Sec-Fetch-Site: cross-site`. Another site's `Host` gives 403.
17. **Both readers** give what the new cases in `tests/ui_parts/display.json` say, and no older case changes.
18. **`leafpeek host-process`** with a table of items gives `icons: null`, has no setting `item_icons`, and takes the `icons` message without an error.
19. **The overlay:** a row with an item is 20 interface pixels high at 100% text size, before and after its icon arrives; names in the column
    start at the same x; a table without items gives exactly the shapes it gave before.
20. **Each canvas** draws a `Picture` inside its rectangle and nowhere else, its colour within 2 of 255 at its own size; a see-through pixel leaves the
    ground as it was.
21. **The platform change** is in commits that touch only `leafpeek/platform/` and tests, and every test passes at the commit before them.
22. **Words:** the design, the README and the setting say what is written above. No text credits OSMS or its maker for the icons, or puts them under CC BY.

## Risks

- **The first look at a long table is slow:** 50 icons take some seconds, 2 at a time (not measured). Names show at once.
- **OSMS moves its icons or stops:** kept ones stay, new items show names alone. A new address needs a new version of LeafPeek.
- **An icon changed by a game patch** can be up to 30 days old.
- **Python without certificates:** python.org's Python for the Mac needs its "Install Certificates" step, or every download fails.
  Names then show alone, and the log says why.
- **A name look-up that the system never ends** leaves a thread behind for each try ("How the 10 seconds are kept"). Icons still come once look-ups work.
- **Not checked:** the look on a real Windows screen, and what OSMS's site does under many LeafPeeks.

## QA plan

For the player, on a Mac and on Windows. Needed: LeafPeek from this branch, and the test plugin `tests/plugins/item_table` copied into the LeafPeek
folder's `plugins`. No account. The overlay needs the game open.

1. **First look.** Open the test plugin's page. Expected: names at once, then icons one after another, sharp, with no row moving. "Leaf" and "Not
   read" keep an empty place. Sorting keeps each icon with its name.
2. **Kept.** Disconnect from the internet, start LeafPeek again and open the page. Expected: the icons are there at once.
3. **Offline from the start.** Still disconnected, move the folder `item-icons` elsewhere and start again. Expected: names alone, no error message.
   Connect again. Expected: the icons come by themselves after some minutes, or at once after a restart.
4. **Off.** Turn off "Item icons" under Settings. Expected: names alone at once, with no empty place. Turn it on: the icons are back.
5. **What is said.** Read the setting's text, the foot of Settings and the README's "What LeafPeek contacts". Expected: clear what is
   downloaded, from where, and what that site sees; the credit is to Nexon.
6. **Overlay** (after its own merge). Expected: the same rows with small icons and readable names, growing and shrinking with the text size.

Not tested here: the Market Analyzer, which gets icons with its new page, and a LeafPeek server. What must not have changed: every other
plugin's card and page.
