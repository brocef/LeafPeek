# Plugins

LeafPeek's core reads the game. Everything that does something with it is a plugin: a program of its own that gets values and events from the core, and draws on the game through one shared overlay.

A plugin is one of several ways to build on LeafPeek; [for-developers.md](for-developers.md) compares them. What the Progression Tracker, the Market Analyzer and Party Quester show is explained in [bundled-plugins.md](bundled-plugins.md).

`leafpeek run` starts the core and every plugin that is on, and shows them on a web page at http://127.0.0.1:8770 (below), whose Controls page captures the game's picture and shuts LeafPeek down, and whose Settings open each plugin's settings file and log. `leafpeek run --overlay`, or a double click, also draws them on the game, as follows. At the top of the game, just right of the minimap, is the **dock**: LeafPeek's mark (drag it to move the dock), for each plugin a dot for its state, a power sign that turns it off and on, and its name (a click hides all that it draws on the game, its card and its marks, and another shows it; for a plugin that is off it opens the settings window at it), a quiet "Capture in N" while a delayed capture counts down, and the Settings and Hide buttons. Hide hides every drawing at once and leaves only the mark and Show. Each plugin's panel is a **card** in a column on the left under the minimap: one surface with its title bar (click it to fold the card to its title, drag it to move the card) and at most 14 lines, then "N more", which shows the rest. Problems and reports are **notices** under the dock, one line each with its colour and mark, the worst first; past three, "N more in Settings" opens the settings window. The dock, the cards and the notices keep clear of what LeafPeek reads (the status bar, the shops, the inventory, the gain messages and the rest of the areas it reads, and the minimap up to its right edge), the cards also of the minimap's map picture, and all of a fixed allowance for the chat box; a card whose room shrinks, at the bottom of its column or above something in the middle of it, shows fewer lines (at least 4) where it is, a card with no free place is folded to its title (click the title to open it anyway), "N more" shows the lines that fit below the card where it is (when even those are not all of them, the card scrolls: its foot
says which lines it shows, Up and Down move it a line, and so does the mouse wheel over the card on the Mac, and on Windows
where Windows gives the overlay the wheel; while it scrolls, the card's body takes the mouse, so clicks there do not reach the
game until "Fewer" closes it), and anything with no free place even so, or dragged over something read, is drawn faint until the mouse is over it. An item description that follows the mouse fades what it meets rather than moving it. Settings opens the settings window, which can be moved by its title bar and is kept where it was left. It lists every plugin (on, on but hidden, or off with its problem); for the one chosen, Configure opens its settings file in a text editor, Start or Stop starts or stops it, Open logs shows its log in Finder, and Report issue opens LeafPeek's issues page. Under **On this overlay** stand the overlay's own settings: Show on game shows or hides the chosen plugin while it keeps running, a switch for each group of its drawings hides that group alone, and the text size and Hide all drawings are for all plugins. For LeafPeek itself the window saves the game's picture as it is now (Capture: a recording of one picture, `capture-` and the time, in the recordings folder; see `docs/recordings.md`; ▾ and ▴ beside it set a delay of up to 30 seconds, counted down on the game, so that the mouse can be put on an item first; a delayed capture closes the window), opens the captures' folder (View screenshots), `settings/core.yaml` (Configure) and the core's log (Open logs), reports an issue, opens the web page in the browser (Open web UI), hides every drawing, and shuts LeafPeek down (after a second click). Clicks on the window never reach the game. The overlay's own settings are in `~/LeafPeekData/overlay.json`, with the places the player dragged things to, for each resolution of the game, and the folded cards, for every resolution (docs/displays.md, "The overlay's own settings").

| Comes with LeafPeek | |
|---|---|
| Debugger | **off until you turn it on,** with Run on its page of the web page or Start in the overlay's settings window; everything that is read and where, with each item outlined and described, and what was noticed last; and what was read before, in violet with its age, where the mouse covers it now; and each part that does not read, with the reason; each kind of drawing can be hidden on the overlay ("Groups of drawings", below) |
| Progression Tracker | EXP, mesos and items in sessions that you start, pause and end, the items from the game's messages and from the inventory when you show it, for which it asks at the start, after a shop or a pause, and at the end; in a panel of its own and nothing else on the game; Show on game in the overlay's settings window hides the panel, and it keeps tracking and saving the session while hidden; it counts EXP even while the level is not read, and says when EXP waits because the level is not read |
| Market Analyzer | what player shops offer and sell, and at what price; beside each row of another player's shop, on the game, how far it is from what the item sold for, green for good deals and red for bad ones, or `-` where too few were seen sold, the price read there and that sold value, and the last price you listed that item for in your own shop; beside the rows of your own shop the same with both market values, sold and listed, without that last price, and with a black percent; beside a sold row only its price and market values, light on dark; beside equipment that can be scrolled, that a hover has still to read its stats, which are then kept with its price, and for later visits of the shop, and once they are read the market value of pieces with the same main stats and enhancements left, or the few prices there are, and what a clean, average one goes for; while the mouse is on such a piece, what is missing to keep its stats and what to do; a web page that says what was read of the item under the mouse, shows the same for the shop open now, with the stats read, lists every recorded item with its icon, what it sold for, what it is listed for and how its price went over 7 days, for equipment that can be scrolled those of a clean, average piece, opens an item under its row or by a search (both market values, your last price, history and who lists it now, and for equipment that can be scrolled the same for pieces with other stats, picked by buttons, with each piece's stats and what was sold in the last 30 days), and shows the newest listings. Below a hovered scrolled item's description, what it would cost on average to make from a clean one, and how far the asking price is from that (`leafpeek price` gives the same by hand) |
| Party Quester | in the stages of a party quest that ask for items, how many of them you hold and how old that number is, once you have pointed at the item; everywhere else nothing. Its `data` has the numbers for a program that wants them, and a page can hand it a party, whose numbers it then draws too |

`leafpeek price` takes the equipment's name and what its description shows as added, for example
`leafpeek price "Blue Avenger" --stats LUK+10 DEX+3 --asking 3999999`; `leafpeek price --help` lists the rest. Its prices are of the world of the last recorded shop whose world is known, which it names once both worlds are recorded.
Neither it nor the Market Analyzer prices equipment whose name several of the game's items share (Blue Moon is a top and an earring),
because a shop's list does not say which one is sold. For the same reason the Market Analyzer shows no percent beside a row whose name is
known to be of different items (Leaf is an Etc item and a hat), unless a hover read which piece of equipment it is, and its web page says when a name's prices can be of different items.

Your own plugins go in `~/LeafPeekData/plugins`. Each plugin's files are in `plugin-data/<name>` in the data folder (`~/LeafPeekData` unless the core's `data_folder` setting names another), and its log is `logs/plugins/<name>.log` there (see "Logs" below).

## The rules

They come from the game's Terms of Service, and hold for every plugin (design section 2). A plugin never:

- reads, writes or attaches to the game process's memory;
- sends keystrokes, mouse clicks or any other input to the game;
- changes, adds, removes or, while running, reads the game's files;
- reads the game's network traffic, or asks the operating system about its connections.

`leafpeek check-rules <your plugin's folder>` finds system functions, packages and commands that break them: packages made to read memory, send input or read network traffic (pymem, pyautogui, pynput, scapy and others), and commands that list processes or connections or capture traffic (tasklist, Get-Process, netstat, lsof, tcpdump and others). It reads only the `.py` and `.rs` files in that folder, not packages installed outside it. Packages and commands with ordinary names are found only where they can mean nothing else: keyboard, mouse, wmi and ahk where an import names them, and ps where it is run (`["ps", "-A"]`, `"ps aux"`). Command words are found in any capitals (`NETSTAT`, `get-process`, PowerShell's `gps`). A package or command not on its list, a name built while your plugin runs, `ps` as the first item of a tuple, or an import split over two lines slips past it. LeafPeek cannot stop a plugin that does, so only use plugins that you trust.

## With the kit

A plugin can be **one file in JavaScript.** It needs no build step and imports nothing: LeafPeek hands it everything it uses, the plugin kit.

**Where it runs.** A player loads the file on a web page that has "Manage plugins", and the browser shuts it in there. LeafPeek's own site does not have that page yet. You can try it on your own computer already, [in a browser](#trying-it-in-a-browser) as a player has it, and [with `leafpeek run`](#trying-it-with-leafpeek).

This is a whole plugin, [`examples/plugins/kill-counter.js`](../examples/plugins/kill-counter.js):

```js
/* leafpeek-plugin
name: kill_counter
title: Kill Counter
version: 1.2.0
kit: 1
events: [exp_received]
reads: []
*/

// LeafPeek calls this function once, when the plugin starts.
export default (leafpeek) => {
  let kills = 0;

  // The game told of EXP that the character received.
  leafpeek.on("exp_received", () => {
    kills += 1;
  });

  // What the plugin shows. LeafPeek asks for it several times a second.
  leafpeek.draw(() => [{ type: "stat", label: "Kills", value: { number: kills } }]);
};
```

- **The comment at the top is the manifest.** LeafPeek reads it before any of your code runs. It holds what `plugin.yaml` holds ("Writing one", below), without `command`, and besides:
  - `name`: 1 to 40 of the letters `a` to `z`, digits, `_` and `-`, and not `core` or a name that Windows keeps for itself, such as `con`, `nul` or `com1`;
  - `version`: three numbers;
  - `kit`: the number of the kit's contract, `1` ("What stays as it is", below);
  - `reads`, which every such file needs, if only as `[]` (["What your plugin reads"](#what-your-plugin-reads));
  - `tables`, if the plugin uses what LeafPeek knows of the game: `[items]`, `[equipment]`, `[maps]` or several (["The game's tables"](#the-games-tables)).
  - `database: true`, if the plugin keeps a database (["A database"](#a-database)). The player reads it before the plugin is loaded.
  - `without_game`, in the manifests of LeafPeek's own plugins, says that a plugin's page is of use while no game is shared. It is for these alone: a file that says it is refused, like one with any other name that LeafPeek does not know.
- **The `default` is a function.** It is called once, and gives LeafPeek your own functions. What the plugin remembers are ordinary variables in it.
- **The file has no browser and no Node.** It cannot reach the internet, a page or a file of the computer. It has [a few small files of its own](#files), and [a database](#a-database) if it asks for one.
- **It has at most 2 MB,** at most 200 settings, and in a text among their defaults at most 10,000 letters. A file with more is refused, and the function for tests says so too.

**Besides `leafpeek` a plugin has these, and nothing else is promised:**

- the JavaScript language itself, such as `Map`, `Math`, `Date` and `Intl`;
- `setTimeout`, `setInterval`, `clearTimeout` and `clearInterval`. What such a function changes is seen at the next drawing;
- `structuredClone`, for a copy of a state that you want to keep;
- `console`, which writes into the plugin's log, as `leafpeek.log` does. In a browser you read the log in the console of the browser's developer tools.

LeafPeek takes away what a browser or Node has besides, such as `fetch` or `process`. An `import` fails.

**What stays as it is.** The number under `kit` grows only when something is taken away from the kit or changes its meaning, and not when something is added. A LeafPeek with a lower number refuses the plugin, and says that it needs a newer LeafPeek.

**What is newer than some players' LeafPeek.** Since the number stays the same when something is added, ask for it with `in` before you read it. `"party_bonus" in event.data && event.data.party_bonus` works with every LeafPeek, and so does `"helpers" in leafpeek`. To read it without asking is an error in a LeafPeek that does not have it yet. `leafpeek.version` says which one it is, such as `"0.5.0"`.

**A wrong input is an error.** A time of the wrong clock or a word that LeafPeek does not know gives no empty answer: the error names the place and, where it can, the right word.

**A misspelt name is an error too,** in everything that LeafPeek gives: `state.vales`, `state.areas.player_shpo`, `state.values.level.vale`, `event.tiem`, `settings.gaol`.

- **What is not there now is no mistake.** A value that was not read yet, or the area of a closed window, is `undefined`: write `state.values.level?.value`.
- **It is an ordinary object otherwise.** `structuredClone`, `{ ...state.values }`, `JSON.stringify` and `console.log` work on it. In a copy a misspelt name is `undefined` again.

### What it draws

`draw` gives a list of parts of the panel and shapes on the game, in any order. ["UI parts"](#ui-parts) lists them with their fields. An entry that is `false`, `null`, `undefined`, `0` or empty is left out, so `shop && { … }` can stand in the list. It is the same in `pieces`, `parts` and `detail`.

**What the player can use has a function beside it:**

```js
/* leafpeek-plugin
name: kill_list
title: Kill List
version: 1.0.0
kit: 1
events: [exp_received]
reads: []
settings:
  goal: {type: integer, default: 100, minimum: 1, description: Kills after which the counter turns green.}
*/
export default (leafpeek) => {
  let kills = [];
  let first = 0; // of the rows of the table that are shown now
  let note = "";

  leafpeek.on("exp_received", (event) => {
    kills.unshift(event.data.amount);
  });

  const reset = () => {
    kills = [];
    first = 0;
  };

  leafpeek.draw((state) => {
    const level = state.values.level?.value;
    const place = state.areas.exp_text;
    return [
      { type: "stat", label: "Kills", value: { number: kills.length }, tone: kills.length >= leafpeek.settings.goal ? "good" : "neutral" },
      level && { type: "row", pieces: [{ text: `at level ${level}` }] },
      { type: "row", pieces: [{ button: "Reset", action: reset }] },
      {
        type: "table",
        columns: ["Kill", "EXP"],
        rows: kills.slice(first, first + 5).map((amount, at) => ({ cells: [{ number: kills.length - first - at }, { number: amount }] })),
        id: "kills",
        total: kills.length,
        offset: first,
        page: (offset) => { first = Math.min(offset, kills.length); },
      },
      { type: "input", id: "note", button: "Save", placeholder: "A note", action: (text) => { note = text; } },
      note && { type: "notice", text: note },
      place && { shape: "outline", x: place.x, y: place.y, width: place.width, height: place.height, tone: "good" },
    ];
  });
};
```

| On | The function | It gets |
|---|---|---|
| a button, in a row or in a value | `action` | nothing |
| a table's row, with an `id` | `action` | nothing |
| `chips` | `action` | the `id` of the choice |
| `input`, with an `id` | `action` | the text that was typed |
| a table with `id`, `total` and `offset` | `page` | the row, from 0, that the player wants to see first |

- **The plugin is drawn again** right after one of these functions.
- **Give the function itself:** `action: () => remove(row)`. With `action: remove(row)` it would be called while the plugin draws, and the kit says so.
- **An id can stand without a function** if the plugin has `clicked`, which then gets it. Without either it is an error, since the click would go nowhere. An `input` and a table with an `id` always need their own function.
- **A click on something that is no longer drawn** is dropped.
- **Do not change `state`.** Its lists stay the same until the next state comes, so `rows.reverse()` turns them round at each drawing. Write `[...rows].reverse()`.
- **`when` and `explains`** are fields of a part at the top of the list: ["Groups of drawings"](#groups-of-drawings), and ["Saying yourself what does not read"](#saying-yourself-what-does-not-read), where `explains` is a list of entries of `state.unread`, or of `[reader, part, code]`.

### Marking a row, and buttons beside rows

This plugin outlines the cheap rows of a player's shop, and lists what it found, [`examples/plugins/price-watch.js`](../examples/plugins/price-watch.js):

```js
/* leafpeek-plugin
name: price_watch
title: Price Watch
version: 1.0.0
kit: 1
events: []
reads: [player_shop]
settings:
  most: {type: integer, default: 5000, minimum: 1, description: "Rows up to this price for one piece get an outline."}
*/

// Outlines the cheap rows of an open shop, and lists their items until the player removes them.
export default ({ draw, settings }) => {
  const prices = new Map(); // the lowest price of each item

  draw(({ values, areas }) => {
    const shop = values.player_shop;
    const area = areas.player_shop;
    // LeafPeek keeps the last value after the shop has closed, so ask `visible` before you draw on the game
    const rows = shop?.visible && area ? shop.value.rows : [];
    const cheap = rows.filter((row) => row && !row.sold && row.price / row.per_bundle <= settings.most);
    for (const { name, price, per_bundle } of cheap) prices.set(name, Math.min(price / per_bundle, prices.get(name) ?? Infinity));

    return [
      // A row's place is counted from the corner of its panel, in pixels of the game's interface
      ...cheap.filter((row) => row.place).map(({ place: [x, y, width, height] }) => ({
        shape: "outline",
        x: area.x + x * area.scale,
        y: area.y + y * area.scale,
        width: width * area.scale,
        height: height * area.scale,
        tone: "good",
      })),
      prices.size > 0 && {
        type: "table",
        columns: ["Item", "Price", ""],
        rows: [...prices].slice(0, 20).map(([name, price]) => ({
          // Every button here says "Delete". Its id names the item, and not the number of the row
          cells: [name, { price }, { button: { text: "Delete", id: `delete ${name}`, action: () => prices.delete(name) } }],
        })),
      },
    ];
  });
};
```

**Where something is.** A shape's place is in pixels of the game's picture.

- An area, such as `state.areas.player_shop`, is in the same pixels.
- A `place` inside of a value is counted from the corner of its panel, in pixels of the game's interface. So `x` becomes `area.x + x * area.scale`, and a width `width * area.scale`.
- `follows` moves a shape along with its row (["UI parts"](#ui-parts), "Shapes that go along").

**A value stays after its panel has closed.** `state.values.player_shop` still holds the last shop then. Ask its `visible` before you draw on the game.

**Ids.** What the player uses comes back to the plugin by its id.

- **A button's id is its text,** unless you give it an `id`. No two things in a drawing may have the same, so buttons "Delete" beside rows need one each.
- **An id names the thing, and not its place in the list.** With `id: "delete 2"` a click could remove another item than the one that the player saw, when the list changed just before it.
- **A button whose text changes needs an `id` too,** such as `Reset (${count})`. Otherwise a click on the old text finds nothing.

### Files

A plugin can keep up to 5 MB, and finds it again the next time. For many records there is [a database](#a-database). This one keeps a list of items, [`examples/plugins/shopping-list.js`](../examples/plugins/shopping-list.js):

```js
/* leafpeek-plugin
name: shopping_list
title: Shopping List
version: 1.0.0
kit: 1
events: [item_gained]
reads: []
tables: [items]
settings:
  count: {type: integer, default: 100, minimum: 1, description: "How many of an item you want when you put it on the list."}
*/

// Keeps a list of items that the player wants, counts what is picked up, and has the list again the next time.
const FILE = "list.json";

export default async ({ draw, files, format, items, on, settings }) => {
  let wrong = "";
  // LeafPeek draws nothing and tells of nothing before this function is over, so the list is there from the beginning
  const wanted = JSON.parse((await files.read(FILE)) ?? "[]");

  const save = async () => {
    // It is written whole. If the browser closes meanwhile, the old list is still there
    await files.write(FILE, JSON.stringify(wanted));
  };

  const add = (text) => {
    const item = items.named(text.trim());
    wrong = item ? "" : "No item has this name";
    if (!item || wanted.some(({ name }) => name === item.name)) return;
    wanted.push({ name: item.name, left: settings.count });
    return save(); // an error in it comes into the plugin's log
  };

  const remove = (gone) => {
    wanted.splice(wanted.indexOf(gone), 1);
    return save();
  };

  on("item_gained", ({ data }) => {
    const one = wanted.find(({ name }) => name === data.item);
    if (!one || one.left === 0) return;
    one.left = Math.max(0, one.left - data.count);
    return save();
  });

  draw(() => [
    { type: "input", id: "add", button: "Add", placeholder: "The name of an item", action: add },
    wrong && { type: "notice", text: wrong },
    wanted.length > 0 && {
      type: "table",
      columns: ["Item", "Still to find", ""],
      rows: wanted.slice(0, 20).map((one) => ({
        cells: [one.name, one.left > 0 ? format.number(one.left) : "done", { button: { text: "Delete", id: `delete ${one.name}`, action: () => remove(one) } }],
      })),
    },
  ]);
};
```

| `leafpeek.files` | |
|---|---|
| `read(name)` | the text of a file, or `null` when there is none of this name. A file that is no text is an error |
| `readBytes(name)` | the same as a `Uint8Array`, for a file that may be no text |
| `write(name, content)` | writes a file whole, in the place of the old one. `content` is a text or a `Uint8Array` |
| `append(name, content)` | adds to the end of a file, and makes it when there is none |
| `move(name, to)` | gives a file another name. It never takes the place of another file |
| `remove(name)` | removes a file. When there is none, nothing happens |
| `list()` | the files, each with `name` and `size` in bytes, in the order of their names |

Each gives a promise.

**Reading first.** The plugin's own function may be `async`. LeafPeek waits for it, 10 seconds at most (60 with `database: true`), and meanwhile asks for no drawing and tells of no event. What happened meanwhile comes afterwards.

**What holds for a file:**

- **It is there whole or not at all.** When the plugin or the browser ends in the middle of a `write` or an `append`, the file is as it was before.
- **It is the plugin's alone.** No other plugin can read it, and there is no way to a folder or to another file.
- **A name is one word with an ending,** such as `list.json`, of at most 100 of the letters `a` to `z`, digits, `_` and `-`. It begins with a letter or a digit. There are no capital letters, since Windows and a Mac take `List.json` and `list.json` for one file. The names that Windows keeps for itself, such as `con.json`, do not work anywhere. A name that ends in `.sqlite3` is kept for databases: `write` and `append` refuse it, and `move` gives a file this ending only if it had it before. None of the three makes a file whose name ends in `.sqlite3-journal`, `.sqlite3-wal` or `.sqlite3-shm`.
- **At most 1 MB for a file, 5 MB for all, and 200 files.** What is too much is refused with an error, and the old file stays. A file can always be written smaller, or removed.
- **In a browser there can be less.** All that LeafPeek keeps there has a limit, and plugins from files have at most 50 MB and 200 files together, the plugins themselves and their settings among them. Your plugin is then refused with the same error, "there is no room for it", also below its own 5 MB, and its page tells the player. So catch the error, and go on without what you could not save.
- **A folder or a link in a file's place** is refused, also by `read`. In `leafpeek run` a person can have made one. It is not taken for a file that is missing, so your plugin does not believe that nothing was kept.

**What is refused** is an error with a `reason`, one word for your plugin to decide by. Its `message` is a sentence for you, and nothing for a player.

```js
  try {
    await files.write("list.json", JSON.stringify(wanted));
    notice = null;
  } catch (error) {
    notice = error.reason === "no room" ? "There is no room to save your list" : "Your list could not be saved";
  }
```

| `reason` | |
|---|---|
| `"no room"` | the plugin has used up its 5 MB, or the browser or the disk has no more |
| `"too large"` | the file would have more than 1 MB |
| `"too many"` | the plugin has 200 files already |
| `"no text"` | `read` of a file that is no text. `readBytes` gives its bytes |
| `"not there"`, `"there already"` | of `move`: there is no such file, or there is one of the new name |
| `"no name"`, `"name of Windows"`, `"other capitals"` | no file can have this name, or not beside one that is there |
| `"a database"` | the name ends in `.sqlite3`, which is kept for databases |
| `"open"` | of `move` and `remove`: your plugin has this database open. Wait for its `close()` |
| `"at the end"` | LeafPeek ends, and there was no time left |
| `"failed"` | everything else, such as a broken disk, or a folder in the file's place |

- **More words can come** with a newer LeafPeek. So decide by those that you know, and have an `else` for every other, as the example does.
- **`FileError` is a type of TypeScript alone,** and there is no class of this name. `error instanceof FileError` does not work. Ask for `error.reason`.

Something else than a text or a `Uint8Array` to write is a mistake in your plugin: a `TypeError`, without a `reason`.

**Saving.**

- **Save when something has changed,** and not at each drawing.
- **The functions are done one after the other,** in the order in which you called them, and each with what you gave it at that moment. You need not wait for one before you call the next.
- **Give the promise back,** as `return save()` above, or `await` it. An error then stands in the plugin's log.
- **LeafPeek takes about 200 of these in 10 seconds,** and 15 MB. Beyond that the kit waits by itself before it goes on. So do not write hundreds of files in the `async` function with which your plugin starts: it has 10 seconds in all.
- **At its end** a plugin has 2 seconds, and the kit waits for files that are still being written. It keeps room for about 1 MB until then. What is given up because the time is over, or because more was written than fits, stands in the plugin's log. When a tab closes, the browser may stop everything at once.
- **What a file holds can be old or broken:** a later version of your plugin reads what an earlier one wrote. Put a file that you cannot read aside with `move`, and do not write over it.

A page or a player can still lose them: when the player deletes LeafPeek's data in the browser, the files go too.

### A database

For many records there is SQLite: a plugin whose manifest says `database: true` can ask its records with SQL. This one keeps which boss was killed when, [`examples/plugins/boss-log.js`](../examples/plugins/boss-log.js):

```js
/* leafpeek-plugin
name: boss_log
title: Boss Log
version: 1.0.0
kit: 1
reads: []
database: true
settings:
  days: {type: integer, default: 365, minimum: 1, maximum: 3650, description: "After so many days a kill is only counted, and its time is forgotten."}
*/

// Keeps when the player killed which boss. They type its name after each kill.
const DAY = 86_400;

export default async ({ clock, database, draw, settings }) => {
  // The whole file is checked here. So open it while the plugin starts, when there is the most time for it
  let db = await database.open("bosses.sqlite3");

  // A later version of this plugin changes its tables here, and sets a higher number
  const { user_version: version } = db.ask("pragma user_version")[0];
  if (version > 1) return draw(() => [{ type: "notice", text: "A newer Boss Log wrote these kills. Load that one again" }]);
  if (version === 0) {
    db.whole(() => {
      db.run("create table kills (id integer primary key, boss text not null, at real not null); create index by_time on kills (at)");
      db.run("create table older (boss text primary key, kills integer not null)");
      db.run("pragma user_version = 1");
    });
  }

  // All of the file lies in memory. So what is old becomes one number for each boss, both steps or none
  db.whole(() => {
    const before = clock.seconds() - settings.days * DAY;
    db.change("insert into older select boss, count(*) from kills where at < ? group by boss on conflict (boss) do update set kills = kills + excluded.kills", [before]);
    db.change("delete from kills where at < ?", [before]);
  });

  // Asked when something has changed, and not at each drawing
  let rows = [];
  const look = () => {
    rows = db.ask(`select boss, sum(kills) as kills, max(at) as last from
      (select boss, count(*) as kills, max(at) as at from kills group by boss union all select boss, kills, null from older)
      group by boss order by last desc limit 20`);
  };
  look();

  let wrong = "";
  let newest = null;

  /** Waits until LeafPeek has the changes, and tells the player when it could not take them. The plugin's log says why by itself. */
  let left, later;
  const save = async () => {
    const its = db;
    clearTimeout(later);
    try {
      await its.saved();
      wrong = "";
    } catch ({ kind }) {
      if (its === left) return; // two changes can fail at once
      if (kind === "not saved") { // the change is still in the open database, and the kit tries again by itself. So ask again, for the notice to go
        wrong = "The last change is not saved yet";
        later = setTimeout(save, 10_000);
        return;
      }
      // There is no room even for what was changed already, or the file is another one. So go back to what LeafPeek has
      left = its;
      wrong = await its.close().then(() => "", () => (kind === "full" ? "There is no room for more kills" : "The last change could not be saved"));
      db = await database.open("bosses.sqlite3");
      newest = null;
      look();
    }
  };
  /** Changes something, all of it or nothing. */
  const keep = async (changes) => {
    try {
      changes();
      look();
    } catch (error) {
      wrong = error.kind === "full" ? "There is no room for more kills" : "The last change could not be saved";
      if (error.kind !== "full") throw error; // into the plugin's log
      return;
    }
    await save();
  };
  const add = (text) => {
    const boss = text.trim().slice(0, 40);
    if (boss) return keep(() => { newest = db.change("insert into kills (boss, at) values (?, ?)", [boss, clock.seconds()]).last; });
  };
  const takeBack = () => keep(() => {
    db.change("delete from kills where id = ?", [newest]);
    newest = null;
  });

  draw(() => [
    { type: "input", id: "add", button: "Killed", placeholder: "The name of a boss", action: add },
    wrong && { type: "notice", text: wrong, tone: "bad" },
    newest !== null && { type: "row", pieces: [{ button: "Take the last one back", id: "back", action: takeBack }] },
    rows.length > 0 && {
      type: "table",
      columns: ["Boss", "Kills", "Last"],
      rows: rows.map(({ boss, kills, last }) => ({ cells: [boss, { number: kills }, last === null ? "long ago" : { time: last }] })),
    },
  ]);
};
```

| `leafpeek.database.open(name)` | a promise of the database. It is made when there is none. The name is one of a file and ends in `.sqlite3`. One is open at a time |
|---|---|
| `ask(sql, values)` | one statement that only reads: a list with an object for each row |
| `change(sql, values)` | one statement that changes something, all of it or nothing. It gives `changed`, how many rows, and `last`, the number of the new row after an `insert` |
| `run(sql)` | one or more statements without values, such as those that make the tables. All or none |
| `whole(does)` | all changes that the function makes, or none when it throws |
| `saved()` | a promise, kept once LeafPeek has all changes made so far |
| `close()` | a promise: hands over what is left, and closes |
| `size`, `most` | bytes that the database has, and may have |

`ask`, `change`, `run` and `whole` answer at once. Write a `?` in the SQL for each value, and never put a player's text into the SQL itself.

**All of it lies in the computer's memory, twice.** SQLite has the whole file in your plugin, and LeafPeek has it once more to save it. So sum up or remove what you no longer need, as the example does with old kills.

- **From a file a plugin has 5 MB** for its database and its other files together, and in a browser sometimes less, as said under ["Files"](#files).
- **Removing rows makes room for new ones.** The file itself does not become smaller. Only one that another program made with `auto_vacuum = full` does.
- **What you delete or change is overwritten** in the file. So something like another player's name is no longer in it after the next save. This is so for what your plugin itself deletes: in a file that another program made, text that was deleted there can still stand in free room until that room is used again.

**Open it while the plugin starts.** The whole file is checked first. With `database: true` a plugin has 60 seconds until its own function is over, and 10 for everything later.

- **Large changes belong there too,** such as new columns for all rows. When a large change or question has taken much memory, LeafPeek may later end the plugin and start it again, once. So keep in the database what matters, and not only in variables.
- **Give your tables a number,** with `pragma user_version`, in the same `whole` that makes or changes them, and look at it after each `open`. A file that a newer version of your plugin wrote opens like any other: change nothing in it, and tell the player.

**When a change is kept**

- **A change goes to LeafPeek within about a second,** by itself. `saved()` says that LeafPeek has it: then it outlasts your plugin, also one that breaks.
- **The browser stores it after that,** mostly within seconds, and it can refuse to. Then the page tells the player. What is not stored yet is lost when the tab is closed. The same holds for `close()`.
- **Nothing is ever kept by half.** After any end the file is the one before a hand-over, or the one after it.
- **Temporary tables** are never saved.

**What goes in and comes out:** texts, numbers and `null`. `true` and `false` are kept as 1 and 0. Refused are bytes, a `Date`, `NaN` and whole numbers beyond `Number.MAX_SAFE_INTEGER`, also in an answer.

**What fails** is an error with a `kind`. Nothing of the statement that failed is kept. When `saved()` or `close()` fails, that undoes no statement: what was changed before is not saved yet, or lost, as the table says.

| `kind` | |
|---|---|
| `"refused"` | wrong SQL, a wrong value, something that is not allowed, or no `database: true` in the manifest. From `open`: a wrong name, one is open already, or LeafPeek could not read the file |
| `"full"` | there is no room for the change, or there was none for those before it |
| `"too long"` | the statement took over 5 seconds |
| `"too much"` | it needed too much memory, its answer has more than 16 MB, or a row would have more than 1 MB |
| `"not saved"` | LeafPeek could not take the changes. From `saved()`: they stay in the open database, and are tried again by themselves. From `close()`: **they are lost**, since the database is closed |
| `"over"` | the database was closed, somebody else changed the file, or SQLite broke. **What LeafPeek did not have yet is lost:** the changes of about the last second, and with `leafpeek run` of 5 seconds or more. Open it again |
| `"damaged"`, `"not usable"` | only from `open`: the file cannot be read, or only another SQLite can use it. It stays as it is. `leafpeek.files.move` can put it aside, under another name that ends in `.sqlite3` |
| `"journal"` | only from `open`: another program may not be done with the file, so it alone may be half written. A journal lies beside it (its name with `-journal` or `-wal` at the end), or the file says that its changes go into a second one. It stays as it is. **Do not move it aside,** as said below |

- **Before you `close()`** wait for `saved()`. When that fails, the changes are still there and you can do something. After a `close()` that fails they are gone.
- **After `"journal"`** the file has to be opened once with the program that left the journal, and closed there: SQLite then puts it right and takes the journal away. Where the journal stays, or the file says that its changes go into a second one, `pragma journal_mode = delete` in that program ends it.
  - **`leafpeek.files.move` is no way out.** The journal stays under the old name. So `open` fails there as before, and the file is parted from what could repair it.
  - **Only when you give the file up,** remove both with `leafpeek.files.remove`, the file and its journal. Then `open` makes a new one.
- **After `"full"` from a change** remove rows, and try again.
- **After `"full"` from `saved()`** other files have taken the room meanwhile. Reading goes on, no change is taken, and the kit asks again every 10 seconds. Your own way out is `close()` and `open()`, as in `save` of the example: the database is then the one that LeafPeek has, without the last changes, and there you can remove rows.
- **After `"full"`, `"too long"` and `"too much"` within `whole`** all of it is taken back, also when your function catches the error.

**What is easily overlooked**

- **`whole` waits for nothing.** Its function cannot be `async`. What it would change after an `await` is not part of it.
- **`returning` works nowhere:** `ask` only reads, and `change` gives no rows. For the number of a new row there is `last`. For anything else ask afterwards, both within one `whole`.
- **`last` counts only after an `insert` that added a row.** When `changed` is 0 it is `null`. After `update`, `delete` and `on conflict … do update`, and with a table `without rowid`, it can be the number of an older row. `changed` does not count what a trigger changed.
- **A misspelt column of a row is `undefined`** and no error, unlike the kit's own names. Name every `max(…)` and `count(*)` with `as`. In TypeScript give the rows a type: `db.ask<{ id: number }>(…)`.
- **`?/2` with a whole number** gives a whole number: 7 becomes 3. Write `?/2.0`.
- **One question for all rows** is much quicker than one for each. Ask when something has changed, and not at each drawing.
- **Not allowed** are `attach`, `vacuum`, virtual tables, `begin` (there is `whole`), and every `pragma` but `table_info`, `index_list`, `index_info`, `user_version`, `page_count`, `freelist_count` and `quick_check`. `references` is a note and is not checked. A pattern for `like` has at most 100 letters.
- **A row has at most 1 MB,** which is 1,000,000 bytes for all its texts together and a few of SQLite's own. A larger one is `"too much"`, and the error says so: "a text or a row would have more than 1,000,000 bytes". Changing fewer rows at once does not help then: divide the texts into several rows. A single text of more than 1,000,000 bytes is `"refused"` as a value, and so is a statement as long as that.
- **A text that is no valid UTF-8** can lie in a file that another program wrote. An answer with one is refused. `select distinct hex(name) from …` finds them, and `update … set name = null where hex(name) = ?` takes one away.

### When something goes wrong

**Where you read the plugin's log:** in a browser it stands in the console of the browser's developer tools, each line with the plugin's `name` before it. No page shows it. With `leafpeek run` it is a file, `logs/plugins/<name>.log`.

| Where the error is | Where it is told |
|---|---|
| in `draw`, `webPanel` or `overview` | in the panel, in place of the list, and in the plugin's log |
| in `data` or `report` | only in the log. The panel is drawn without them |
| in the function of an event, in an `action`, `page` or `clicked`, in `handed`, `settingsChanged` or `end` | only in the log. The plugin goes on |

- **A mistake is told with its place,** such as `item 2 of draw, row 14, cell 3, number is NaN`: the second entry of the list that `draw` gave. Entries that are left out count too.
- **The same error is written once** for each function, and then counted.
- **An error can hold a name.** The kit's own errors never say what your plugin gave where that can be another player's name: they say its kind and its place, and call a field that LeafPeek does not know `field 2`. JavaScript's own can: `Cannot read properties of undefined (reading 'MadeUpPlayer')`. So keep names out of the
  keys of objects, and use a `Map`.
- **`play` says more** (below): also why LeafPeek would refuse a drawing.
- **In a browser a plugin from a file is turned off at once** when it gives no drawing for 10 seconds, when it is not ready 10 seconds after its start (60 with `database: true`, and then only at the third time in a row), at an error while it starts, and when it fills the memory. One that sends far too much is ended, starts again after 45 seconds, and is off at the third end in 10 minutes. "Manage plugins" says why, and there the player starts it again.
- **So never work for long at one go,** and think of a computer that is many times slower than yours. These are known to take too long there:
  - a large table that is made before the plugin is ready. Make it in parts, later;
  - more than some 200 small file operations at the start. The kit holds the next ones back for up to 10 seconds then, on a quick computer too. Keep what belongs together in one file;
  - several slow questions to the database in one drawing. Ask one for each drawing, and keep the answers.

### What the kit has

| | |
|---|---|
| `on(kind, does)` | calls `does(event)` at each event of this kind (["The events"](#the-events)). The manifest has to name the kind under `events` |
| `draw(gives)` | `gives(state)` is the panel and the shapes |
| `webPanel(gives)`, `overview(gives)` | the lists for web pages ("UI parts"). With `null` they show the panel; an empty list is a page with nothing on it |
| `data(gives)` | `gives(state)` is whatever JSON can hold, for pages that want more. Asked before `draw`, with the same state |
| `settings`, `settingsChanged(does)` | the plugin's own settings. It is one object, which always holds them as they are now, and which a plugin can only read. A setting with `local: true` is there only in local development, and to read it in a web page is an error: ask `"folder" in settings` first |
| `handed(does)` | what a page hands the plugin (["What a page hands a plugin"](#on-a-web-page-and-for-other-programs)) |
| `clicked(does)` | a click on what has an `id` and no function |
| `files` | the plugin's own files (["Files"](#files)) |
| `database` | the plugin's own database, with `database: true` in the manifest (["A database"](#a-database)) |
| `end(does)` | the plugin ends, and has 2 seconds at most. `does` may be `async`. It is a last chance and no promise: when the tab closes, the browser may stop everything at once. So save as you go |
| `where` | `"page"` in a web page, `"program"` on a developer's computer |
| `clock.seconds()`, `clock.date()` | seconds since 1970; the date and time with its zone |
| `clock.secondsOf(time)` | the seconds since 1970 of a state's or an event's `time`, or of a value's `read_at`. Those are on LeafPeek's own clock, which is no date: write `{ time: clock.secondsOf(event.time) }` in a drawing. LeafPeek has every time in seconds, and refuses the milliseconds of `Date.now()` |
| `version` | LeafPeek's version |
| `helpers` | answers to questions that many plugins have, such as how much EXP an hour brings (["The kit's helpers"](#the-kits-helpers)) |
| `items`, `equipment`, `maps` | what LeafPeek knows of the game (["The game's tables"](#the-games-tables)) |
| `format` | numbers, prices and times as texts: `number`, `price`, `exactPrice`, `priceRange`, `age` and `clock` (["Texts and colours"](#texts-and-colours)) |
| `look` | the colours of LeafPeek's look (the same) |
| `limits`, `room(list)` | the ["limits"](#ui-parts) of a drawing, and how much of them this list takes. Both have the names of the table there: `room(list).entries` is at most `limits.entries` |
| `log(text)` | a line in the plugin's log (["What a log may keep"](#logs)) |
| `report(gives)` | what a report of LeafPeek's development mode keeps of the plugin. It is asked only in that mode, after `draw`; `null` says that there is nothing. So far LeafPeek takes it from its own plugins alone |

**Call these while the plugin starts,** in its own function: `on`, `draw`, and all that take a function of yours. Later, such as inside of `draw`, they are an error. If the function is `async`, it starts until its promise is kept ("Files", above).

**Types.** `npm run build:kit` writes them into one file, `web/plugin-kit/dist/plugin-kit.d.ts`. With it beside your plugin an editor knows every field, in plain JavaScript too:

```js
/** @type {import("./plugin-kit.js").Plugin} */
export default (leafpeek) => {};
```

### Every picture

LeafPeek does not look closely at each picture that comes. Between two looks it reads only what changes fast. A plugin gets a state for each look, and that is right for nearly all of them.

One that **only shows** what the game shows can ask for more, with `every_picture: true` in its manifest:

- **Its `draw` is then called for each picture,** with the newest values. It gets no more than other plugins do, only sooner.
- **`state.look`** is `false` where the picture is only for showing. Count and remember nothing by such a state: a value that was misread once can stand in it. Events come as they do for every plugin.
- **In a web page there is no difference:** each picture that is read there is a look, five in a second at most. So it matters only in local development.

### The events

What `event.data` holds, for each `event.kind`. When each comes is said in [design.md](design.md), sections 7.5 and 8. Every event has besides `time`, `stint` and `sequence`.

| Kind | `data` |
|---|---|
| `stint_started` | a character came into sight. `size`: the picture's width and height |
| `stint_ended` | `reason`: `character_changed`, `character_unknown`, `another_window` or `window_gone`; `character_name` or `null` |
| `game_window_found` | `size` |
| `game_window_lost` | nothing |
| `capture_paused` | no pictures come. `reason`: `window_gone`, `minimized`, `off_screen`, `permission_missing`, `timed_out`, `failed` or `stream_lost` |
| `capture_resumed` | they come again. `reason`; `length`: how many seconds there were none |
| `identity_check_started` | nothing. LeafPeek is not sure whether it is still the same character |
| `identity_check_ended` | `outcome`: `same_character`. If it is another one, `stint_ended` comes in place of this |
| `problem` | `text`: what keeps LeafPeek from reading; `panel`, if it is about one |
| `problem_ended` | `text`, `panel` |
| `events_dropped` | the plugin was too slow. `kinds`: how many of each kind are gone |
| `value_changed` | `old` and `new`: the values that are read together, by name; `first`: there were none before, and `old` is `null`; `across_gap` |
| `whereabouts_changed` | `server`, `channel`, each `null` if it is not known; `since`: from when on it was surely so |
| `level_up` | `old`, `new`, each `null` if it did not read; `across_gap` |
| `exp_progress` | `amount`: below 0 for a loss, and `null` if it cannot be told, for the `reason` (`table_missing`, `level_unknown`); `estimated`; `across_gap`; `gained`, `lost` and `net` of the whole stint |
| `died` | `exp_lost` or `null`; `across_gap` |
| `death_updated` | `exp_lost`: the loss became known, or grew |
| `revived` | nothing |
| `exp_received` | the game's message. `amount`; `party_bonus` |
| `mesos_gained` | `amount` |
| `item_gained` | `item`: its name; `count`; `category`; `id`, which is `null` when several items have the name; `ids`: all of them |
| `item_not_in_table` | `item`, `count`, `category`: LeafPeek does not know the name |
| `new_item` | `item`, `category` or `null`, `seen_in`: an item that the tables do not have was seen for the first time |

- **`across_gap`** is `true` when no pictures came meanwhile, so that it can have happened at any time in between.
- **One value alone:** `on("value_changed:level", …)` is called only when the level is another one than before. `on("value_changed", …)` comes for every change, with `old` and `new` of all values that are read together, also of those that stayed the same.
- **For a new level take `level_up`.** `value_changed:level` also comes when the level is read for the first time, and with another character.
- **Changes are told of** `level`, `exp`, `exp_percent`, `exp_format`, `hp`, `hp_max`, `mp`, `mp_max`, `character_name`, `job` and `map`. At any other value look in `draw`, in `state.values`.
- **In TypeScript** `event.data` has the type that belongs to the kind.

### The game's tables

LeafPeek comes with tables of the game's items, equipment and maps. **A plugin gets those that its manifest names under `tables`.** Then they are simply there: no file to open, and nothing to wait for.

This plugin adds up what an NPC would pay for everything that was picked up:

```js
/* leafpeek-plugin
name: npc_value
title: NPC Value
version: 1.0.0
kit: 1
events: [item_gained]
reads: []
tables: [items]
*/
export default (leafpeek) => {
  let mesos = 0;
  let unknown = 0;

  leafpeek.on("item_gained", ({ data }) => {
    const price = leafpeek.items.npcPrice(data.item);
    if (price === null) unknown += data.count;
    else mesos += price * data.count;
  });

  leafpeek.draw(() => [
    { type: "stat", label: "An NPC pays", value: { price: mesos } },
    unknown && { type: "notice", text: `and ${leafpeek.format.number(unknown)} without a known price` },
  ]);
};
```

**`leafpeek.items`**, with `tables: [items]`:

| | |
|---|---|
| `named(name)`, `named(name, "Use")` | the item of this full name, or `null`. The second looks in one category alone: `Equip`, `Use`, `Setup`, `Etc` or `Cash` |
| `allNamed(name)` | a list, since a name can be in several categories |
| `byId(id)` | the item with the game's ID, or `null` |
| `several(name)` | whether several items have this name |
| `npcPrice(name)` | what an NPC's shop pays for one. `null` where that is not known, or where items of the name differ in it |
| `lookAlikes(name, tab)` | the names that an item can have which LeafPeek knew by its picture, in this tab of the inventory: `equip`, `use`, `setup`, `etc`, `cash` or `deco`, as `state.values.inventory` has it. Empty when the picture tells which it is |
| `pictureKnown(name)` | whether LeafPeek knows the item's picture |
| `straight(name)` | the name with straight apostrophes, to compare names yourself. The functions here take both kinds |

An item has `name`, `category`, `ids`, `id` (`null` when several have the name), `sub_category`, `sub_categories`, `cash`, `one_item` and `npc_price`.

**`leafpeek.equipment`**, with `tables: [equipment]`:

| | |
|---|---|
| `of(name, gender, kind)` | every piece with this full name. `gender` (`"F"`, `"M"`) and `kind` can be left out |
| `byId(id)` | the piece with the game's ID, or `null` |
| `sameBuild(one, other)` | whether two pieces have the same standard stats, slots and kind |
| `kindOfType("Outfit")`, `typeOfKind(105)` | from the type in a description to the kind, and back; `null` for none |
| `scrollsFor(kind)` | the scrolls for this kind, each with `name`, `kind`, `tier`, `success`, `destroy` (chances from 0 to 1) and `adds` |
| `shared(name)` | of a name that several of the game's IDs have: `"one item"`, `"different items"` or `"not known"`; `null` for any other |
| `statNames` | the names of all stats |

A piece has `id`, `name`, `gender`, `kind` (the first three digits of its ID), `slots` and `stats`, such as `{ "Weapon Def.": 5 }`.

**`leafpeek.maps`**, with `tables: [maps]`: `byId(id)`, and `titled(street, name)`, a list, since several maps can have one title. A map has `id`, `name`, `street`, `region` and `town`.

- **Nobody can change a table.** What the functions give is LeafPeek's own.
- **A name that did not read is `null`,** and these functions refuse it: `slot.name && leafpeek.items.npcPrice(slot.name)`.
- **A word that is none of those here,** or a number as a text, is an error too: `named(name, "use")`, `byId("2000000")`. A name that no item has is no mistake, and gives `null` or an empty list.
- **A table that the manifest does not name** gives an error that says how to name it.
- Where the tables come from, and what is not in them: [docs/game-data.md](game-data.md).

### Texts and colours

A value such as `{ number: 1380000 }` or `{ price: 1380000 }` is written by LeafPeek itself. **`leafpeek.format`** is for a number inside a text:

| | |
|---|---|
| `number(1234.5)`, `number(1234.5, 2)` | `1,235`, `1,234.50` |
| `price(1380000)`, `price(1380000, true)` | `1.38M`, `~1.38M` |
| `exactPrice(1380000)` | `1,380,000` |
| `priceRange(744000, 1380000)` | `744K – 1.38M` |
| `age(53)` | `53 s ago` |
| `clock(time)`, `clock(time, "UTC")` | `2026-12-15 14:03`, in the player's time zone or in the one named. `time` is in seconds since 1970: for an event write `clock(leafpeek.clock.secondsOf(event.time))` |

**`leafpeek.look`** has the colours of LeafPeek's look, for a shape that needs a colour of its own: `look.colours.canopy`, and for each `tone` its `colour`, its `mark` and its `chip` with `fill` and `text`, such as
`look.tones.warning.chip.fill`. Where a `tone` will do, take that ([docs/look.md](look.md)).

### Trying it in a browser

So a player will have it. LeafPeek's repository has a small page for this, which runs on your computer alone. You need a copy of the repository, Node 24, and Rust with a Clang ([what exactly](browser-reader.md#making-the-files)). In the repository's folder:

```sh
npm ci
npm run build:reader-page
node tools/reader-page.mjs --open
```

The last command builds LeafPeek, which takes some minutes the first time, and opens the page. It has to be Chrome or Edge: if another browser opens, give one of them the address that the command prints.

1. **Press "Manage plugins"** in the side bar, then "Load a plugin from a file", and choose your file, or `examples/plugins/kill-counter.js` to begin with.
2. **Read what the page says of it.** So you see what your manifest asks a player for. Then press "Load".
3. **Press "Share the game's window"** at the top. Your plugin starts only now. Without the game you can share any other window: your plugin runs then and gets no values.
4. **Press "Its page and settings"** to see what it draws.

- **After each change of your file** press "Load its file again" on "Manage plugins". You are asked only if the manifest wants something new. The button is there until the page is loaded anew. After that, choose the file once more.
- **Its log and its errors** stand in the browser's console ("When something goes wrong", above).
- **A manifest that LeafPeek does not take** is refused, and the page shows the reason in LeafPeek's words.
- **What you load stays** in this browser for the next time, with the plugin's files. Use one tab at a time: a second one waits until the first is closed.
- **It may not have the names of other players:** a shop's `seller` and `title` come as if they did not read, and "Character Info" not at all.

### Trying it with LeafPeek

`leafpeek run` starts a plugin's file on your own computer. It needs:

- **a copy of LeafPeek's repository,** and a LeafPeek that was built in it and lies there: `cargo run --release -p leafpeek -- run`, in `rust/`;
- **Node 24 or newer,** in a folder that `PATH` names. One that is too old may stand before it. Without it the plugin is off, and its page says so.

Put the file into `~/LeafPeekData/plugins`, beside the folders of other plugins. Its own name does not matter, as long as it ends in `.js`: the plugin is called what `name` in the manifest says. Then start LeafPeek.

**This is no protection.** The file is a program with all your own rights here. LeafPeek takes the names of Node away, as it takes away those of a browser, so that you notice what a plugin will not have. A file that wants to can get at them all the same. So start only files that you trust.

- **After a change of the code** turn the plugin off and on, on its page under Settings: each start reads the file anew.
- **After a change of the manifest** start LeafPeek again. Until then the old one holds, and the plugin's log says so.
- **What is wrong with a manifest** stands in LeafPeek's log, `logs/core.log`, such as `the manifest: it needs a "version" of three numbers`. The plugin is then left out.
- **Its files** lie in `~/LeafPeekData/plugin-data/<name>`, as they are, and you can look into them. They have the same limits there. A file that you put there yourself is not written over: a name that differs from it only in capital letters is refused.
- **Its database** lies there too. It needs SQLite's program, which `npm ci` and `npm run build:store` make once in the repository's folder. Besides Node that takes Rust and a Clang that can make WebAssembly: on a Mac its own, and on Windows that of LLVM ([CONTRIBUTING.md](../CONTRIBUTING.md#building-the-reader-for-web-pages)). Here the whole file is written anew each time, so changes go over every 5 seconds at most, and on a slow disk less often. `saved()` and `close()` write at once. When another program has changed the file, nothing is written over, and the database is `"over"`. Missing room stands in the plugin's log alone, and not on its page. And the plugin is never started anew for its memory.
  - **While another program holds the file,** or has begun to change it with SQLite, and while the disk is full, `saved()` fails with `"not saved"`. The changes stay, you can go on changing, and it is tried again every 10 seconds. A `-journal` or `-wal` beside the file that a program left when it broke counts as a change that has begun: open the file once with that program, and close it.
  - **End LeafPeek before you change the file with another program.** Looking at it is fine. On a Mac and on Linux the kit cannot see a change that the other one has announced and not begun, and what it then writes is lost.
  - **The plugin's end does not wait for that longer than some seconds.** If the file is still held then, or the disk still full, the last changes are lost, and the log says so. The file is whole.
  - **Use the folder with one LeafPeek at a time.** LeafPeek itself sees to that, but on a disk that knows no locks, such as some network drives, it cannot, and two would lose changes of each other's.
- **An error while the plugin starts** stands in its panel and in its log.
- **`console.log`** writes into the plugin's log, `logs/plugins/<name>.log`, and never between the messages.
- **An error in a timer** or in a promise is told in the log, and the plugin goes on.
- **One that ends or hangs** is started again, and is turned off after five times in 10 minutes, as any plugin. Nothing else stops for it.
- **It ends with LeafPeek,** also when LeafPeek itself is ended without a word while the plugin loops.
- **A name can be there once.** Of two files with one name the second is left out, and so is one with the name of a plugin of LeafPeek's. The log says so.

### Trying it without the game

The kit's function for tests hands a plugin messages and says what it drew:

```js
import assert from "node:assert/strict";
import { test } from "node:test";
import { event, play, state } from "@leafpeek/plugin-kit/testing";

const plugin = new URL("./kill-counter.js", import.meta.url);

test("two kills are counted", () => {
  const { last, log } = play(plugin, [event("exp_received", { amount: 40 }), event("exp_received", { amount: 55 }), state({ level: 12 })]);
  assert.deepEqual(last.panel, [{ type: "stat", label: "Kills", value: { number: 2 } }]);
  assert.deepEqual(log, []); // nothing failed, and LeafPeek would take the drawing
});
```

- **So far this works only in a copy of LeafPeek's repository,** after `npm install` and `npm run build:kit`: the kit is not published yet. Your file and its test can lie in any folder of it.
- **`play` takes the plugin's file,** so that the manifest at its head counts too. It looks at the manifest as LeafPeek does, fills in the settings' defaults, and leaves out the panels that the manifest does not name. It also takes the function alone: then it knows no manifest, and no defaults.
- **It says the words of LeafPeek's log** for a manifest that LeafPeek would not take. It reads only plain YAML: an unusual form, such as `010`, `1:30` or a date without quotes, is an error in a test alone.
- **It can be in TypeScript,** `kill-counter.ts`, as far as that adds only types: Node takes them away, and refuses an `enum`. LeafPeek itself takes JavaScript alone.
- **The file runs as in LeafPeek:** anew for each `play`, so that no variable is left from the test before; without an `import`; and without what Node has and a plugin will not. This is no protection: only test files that you trust. It also cannot wait with `await` outside of a function.
- **A test's own mistakes are errors as well:** `state({ levl: 3 })`, a kind of event that there is not, or a setting that the manifest does not declare. A click on something that is not drawn is told in the log.
- **The log says what went wrong,** and why LeafPeek would refuse a drawing: `LeafPeek would refuse this drawing. panel 2, stat: it has no value.` LeafPeek itself has the last word; `play` goes by the same description of the parts.
- **`state(values)`** is a state in which these values have just been read. A second object sets other fields: `state({}, { time: 8 })`.
- **What the player does** is a message as ["In another language"](#in-another-language) has it: `{ type: "click", id: "Reset" }`.
- **A third object** says what is around the plugin: `settings` that are others than the defaults, `date` at LeafPeek's time 0, `where`, and `development` for `report`. The clock goes on with the `time` of the messages.
- **`ended`** is a promise that is kept once the plugin's `end` is over, after `{ type: "goodbye" }`.
- **Files lie in the computer's memory** in a test. `files` in the third object puts some there before the plugin starts, each a text or a `Uint8Array` by its name, and what `play` gives has `files` as they are afterwards.
- **`await playInTurn(plugin, messages)`** is for a plugin that waits for something, as one with files does. It waits for the plugin's start, and gives it a message only when it is done with the one before. `play` waits for nothing, and says so when the plugin's function is `async`.
- **A plugin with a database** is played with `playInTurn` too, once `npm run build:store` has made SQLite's program. The database lies among `files`, as bytes that any SQLite can open. Each change is there after the message that made it, without the second that it takes in LeafPeek. `room` in the third object says how many bytes all files may have together, so a test can see what your plugin does when there is no room. The time of `datetime('now')` is the test's. It stands still within a message, so no statement is ever `"too long"` there.
- **The game's tables** a test hands over itself. In LeafPeek's repository they lie in `leafpeek/tables/`:

```js
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { event, play, state, tableTexts } from "@leafpeek/plugin-kit/testing";

const plugin = new URL("./npc-value.js", import.meta.url);

test("two caps are worth 600 mesos", () => {
  const tables = tableTexts(["items"], (file) => readFileSync(`leafpeek/tables/${file}`, "utf8"));
  const { last, log } = play(plugin, [event("item_gained", { item: "Brown Skullcap", count: 2 }), state()], { tables });
  assert.deepEqual(last.panel, [{ type: "stat", label: "An NPC pays", value: { price: 600 } }]);
  assert.deepEqual(log, []);
});
```

- **`playBook(plugin, text)`** plays an answer book, a file that holds many messages with the drawing that has to follow each. LeafPeek's own plugins are tested so. **`await playBookInTurn(plugin, text)`** does the same for a plugin with files: it waits as `playInTurn` does, lays the files that the book names, and compares what the plugin left there. The system's own words in a notice such as "could not save the session: Is a directory" are not compared: `leftOut` of what it gives has them, for your test to look at.
- **A book of a plugin with a database** needs its file's name: `await playBookInTurn(plugin, text, { database: { file: "scans.sqlite3" } })`. In a line of the book `database` has, for each table that changes, the rows that are `gone` and `new`, each with its rowid first. After each message all tables have to hold what the book has by then.
  - **`laid`** of a line can put a database there first: `{"scans.sqlite3": {"database": {"schema": [the statements that make it], "rows": {table: [each row, with its rowid first]}}}}`. Triggers are made after the rows are in.
  - **When your plugin's tables are others than the book's,** such as after you changed them, `asks` has for each table of the book a question that gives its rows from yours. Its first column is the row's number in the book, which has to be a whole one, or the question leaves it out. Then the rows are compared by what stands first after it, and their order counts only where that is alike. `made` makes the file's bytes of what the book lays.
- **LeafPeek's own clock is not the computer's.** `ahead` in the first line of a book's run says by how many whole seconds the computer's is ahead. Then `clock.seconds()` is so much more than a state's `time`, as it is when LeafPeek runs, and just `ahead` from the start until the first state. Without it both are the same, and nobody notices when a plugin mixes them up.

## The kit's helpers

`leafpeek.helpers` answers questions that many plugins have, as LeafPeek's own plugins answer them:

| Question | Helper |
|---|---|
| How much EXP does an hour bring? | [`RateTracker`](#a-rate-and-time-that-does-not-count) |
| How long did the player really play? | [`Stretches`](#a-rate-and-time-that-does-not-count) |
| Is the player there? | [`Presence`](#whether-the-player-is-there) |
| Which row of a shop is this, also on its second page? | [`ShopSlots`, `slotOf`](#the-rows-of-a-players-shop) |
| What stands in the rows that the mouse covers? | [`RememberedShop`](#the-rows-of-a-players-shop) |
| How do I show a picture between two looks, and remember nothing of it? | [`copy()`](#a-copy-for-a-picture-between-two-looks) |
| The same for another list, such as the inventory? | [`covered`](#any-other-list-under-the-mouse) |
| Where in the window is a row, and where is the mouse? | [`shopWindow`, `hoveredPoints`](#places-in-the-shops-window) |
| Is this a new look at the game, or the last one again? | [`lookedAt`](#whether-a-look-is-new) |
| Which world and channel is it now? | [`whereaboutsInWords`](#the-world-and-the-channel-in-words) |
| Is this shop the player's own? Whose is it? | [`sameName`, `compareLetters`](#names-of-players) |

- **Those with a capital letter are made with `new`,** once, where your plugin starts. They remember what you give them. The others are plain functions and numbers.
- **All times are in seconds, on the clock of `state.time`** and of an event's `time`. `leafpeek.clock.seconds()` is another clock. A helper that is given a time refuses one of that clock. One that is given a whole state, such as `RememberedShop`, `ShopSlots`, `lookedAt` and `Presence.see`, takes the times in it as they are: hand it the state that `draw` got, unchanged. To show such a time as a date, take `leafpeek.clock.secondsOf(time)`.
- **`null` means that it is not known.** No helper guesses.

### A rate, and time that does not count

This shows the EXP per hour. While no pictures come the rate stands still, and afterwards it goes on from there:

```js
export default (leafpeek) => {
  const { RateTracker, Stretches } = leafpeek.helpers;
  const leftOut = new Stretches();
  let exp;
  const reset = () => { exp = new RateTracker({ minutes: 10, leftOut }); };
  reset();

  leafpeek.on("exp_progress", ({ time, data }) => {
    if (data.amount > 0) exp.add(time, data.amount);
  });
  leafpeek.on("capture_paused", ({ time }) => leftOut.begin("no pictures", time));
  leafpeek.on("capture_resumed", ({ time }) => leftOut.end("no pictures", time));

  leafpeek.draw(({ time }) => {
    const rate = exp.perHour(time);
    return [
      { type: "stat", label: "EXP per hour", value: rate === null ? "not yet" : { number: Math.round(rate) } },
      { type: "row", pieces: [{ button: "Reset", action: reset }] },
    ];
  });
};
```

The manifest needs `events: [exp_progress, capture_paused, capture_resumed]` and `reads: []`.

**`RateTracker`** looks back over the last `minutes` that count, 10 if you do not say.

- **`add(time, amount)`** takes in an amount. The first one only starts the clock, since nobody knows how long it took to gain.
- **`perHour(time)`** is `null` until 30 seconds count (`RateTracker.shortest`).
- **To begin anew** make a new `RateTracker`, and keep the old `Stretches`, as `reset` does here. A new `Stretches` would not know of a pause that goes on just then.
- **`add` takes the time first, and then the amount.** An event has the time of its picture, so it may come late: an amount from before the last one still counts, and one from before the start does not. Only a time more than a day before the last one is refused.
- **An amount that is `null`** cannot be told, as `exp_progress` has it sometimes. It changes nothing.
- **Without `leftOut`** the tracker keeps the time that it leaves out itself. `skip(start, end)` then tells it of a stretch.

**`Stretches`** is time that does not count. Each second is left out once, however many reasons there are.

- **`begin(reason, time)` and `end(reason, time)`** are for what goes on, such as a pause. Time counts again once no reason is open. `cancel(reason)` says that there was no such stretch after all.
- **`add(start, end)`** is for a stretch that is over.
- **`seconds(start, end)`** says how much between two times is left out: `end - start - leftOut.seconds(start, end)` is how long the player really played.
- **`since`** is when time stopped counting, or `null`. `goesOn(reason)` and `begun(reason)` say it for one reason, and `all()` lists every stretch.
- **`forget(before)`** drops what is long over.

### Whether the player is there

`Presence` tells it from the pictures alone, never from the keys or the mouse. A sign is what seldom happens unless somebody plays: EXP that rises, a gain message, HP that falls, another map, a window that opens.

```js
export default (leafpeek) => {
  let presence = null;
  let away = 0;

  const ended = (silence) => {
    if (silence?.away) away += silence.end - silence.start;
  };
  for (const kind of ["exp_progress", "exp_received", "mesos_gained", "item_gained", "stint_started", "game_window_found", "capture_resumed"]) {
    leafpeek.on(kind, (event) => ended(presence?.hear(event)));
  }

  leafpeek.draw((state) => {
    presence ??= new leafpeek.helpers.Presence(state.time);
    ended(presence.see(state));
    return [
      presence.awaySince !== null && { type: "notice", text: "Nobody seems to be there" },
      { type: "stat", label: "Away", value: `${Math.round(away)} s` },
    ];
  });
};
```

The manifest needs `events: [exp_progress, exp_received, mesos_gained, item_gained, stint_started, game_window_found, capture_resumed]` and `reads: []`.

- **It begins with the `time` of a state.**
- **Give it every state and every event** that can hold a sign, in the order in which they come.
- **`awaySince`** is the time of the last sign once the player is away, after 120 seconds without one. `new Presence(time, { awayAfter: 300 })` waits longer.
- **`awayAfter` can be read and set later,** as `presence.awayAfter = 300` when the player changes a setting of yours. A silence that lasts already goes on, and the new time counts from the next state. Who is away already stays so until the next sign.
- **`see` and `hear` give the silence that a sign has just ended,** or `null`: its `start`, `end`, `sign` (such as `"another map"`), and `away`, whether it was long enough.
- **`sign(time, words)`** is for a sign that only your plugin knows, such as a click on its button.
- **It knows only what your plugin gets.** Windows count without being named in `reads`; EXP, HP and the map are always read.

### The rows of a player's shop

The mouse and the description of an item cover some rows, and those are `null` in `state.values.player_shop`. The window shows six rows at a time, so a row on the second page looks like one on the first. Two helpers mend that:

```js
export default (leafpeek) => {
  const { RememberedShop, ShopSlots } = leafpeek.helpers;
  const shop = new RememberedShop({ isItem: (name) => leafpeek.items.allNamed(name).length > 0 });
  const slots = new ShopSlots();

  leafpeek.draw((state) => {
    shop.follow(state);
    slots.follow(state);
    if (!state.values.player_shop?.visible) return []; // no shop is in sight
    return [
      { type: "row", pieces: [{ text: slots.pageText() }] },
      ...shop.rows.map(({ entry, remembered }, at) => ({
        type: "row",
        pieces: [{ text: `${slots.rowText(at)}: ${entry?.name ?? "covered"}` }],
        tone: remembered ? "remembered" : "neutral",
      })),
    ];
  });
};
```

The manifest needs `reads: [player_shop, descriptions]` and `tables: [items]`.

Give both every state, also those without a shop: so they know when it was closed. `RememberedShop` keeps its rows for 2 seconds more, since a picture can miss the window.

**`RememberedShop`** is **for showing only.** A covered row can have been sold meanwhile. What you save, count or compare must come from `state.values.player_shop`.

- **`rows`** are the places of the list, from the top. Each has its `entry` (the row, or `null`), `remembered`, `readAt`, `coveredSince`, `left` (its page was turned away since) and `byBar` (the scroll bar said which page it is on).
  They belong to the helper: read them, and change nothing in them.
- **`page` and `pages`** say which page is in sight and how many there are. A page is `"top"`, `"bottom"`, or the bar's `scroll_position` between them.
- **`underMouse`** is the place whose description is open, where that is certain.
- **`isItem`** says whether an item has a name. With it, a row that was sold is forgotten as soon as the description over its place names another item. `movedFrom` is then the first place that is no longer as it was. Without it, `new RememberedShop()`, such a row
  stays until its place reads again.

**`ShopSlots`** knows the true place of a row.

- **`rowText(at)`** is `7`; `7?` where that is only likely, since a longer list is still possible; and `?+1` where the page is not known. `pageText()` is `page 2 of 3`.
- **`spot(at)`** is what to keep of a row. `slotOf(spot, slots.pages)` gives its `number` and whether it is `certain`, also later, when more pages were seen.
- **`number`** grows when the list is another one: what you kept by page is then of the old one.
- **`length`** says how many of the rows in sight belong to the list. The others are empty places below it.

### A copy for a picture between two looks

A plugin with [`every_picture`](#every-picture) may remember nothing by a state whose `look` is `false`: a row can be misread in it. So give the looks to your own `RememberedShop` and `ShopSlots`, and each picture between to a copy, which you throw away:

```js
export default (leafpeek) => {
  const { RememberedShop } = leafpeek.helpers;
  const shop = new RememberedShop();

  leafpeek.draw((state) => {
    const now = state.look === false ? shop.copy() : shop;
    now.follow(state);
    return now.rows.map(({ entry }) => ({ type: "row", pieces: [{ text: entry?.name ?? "not known" }] }));
  });
};
```

The manifest needs `reads: [player_shop, descriptions]` and `every_picture: true`.

**`copy()`**, which both have, gives another one that knows the same. What either is given from then on changes nothing in the other.

### Any other list under the mouse

`covered.remember` does the same for a list of your own choice. This one is the inventory:

```js
export default (leafpeek) => {
  const { covered } = leafpeek.helpers;
  let memory = null;

  leafpeek.draw(({ values }) => {
    const inventory = values.inventory;
    if (!inventory?.visible) {
      memory = null; // another window may open next
      return [];
    }
    const { tab, slots } = inventory.value;
    const picture = slots.map((slot) => ({ entry: slot.name && { name: slot.name, count: slot.count }, place: slot.place }));
    const found = covered.remember(memory, [tab, values.inventory_part?.value], picture, inventory.read_at);
    memory = found.memory;
    return found.places.filter(({ entry }) => entry).map(({ entry, remembered }) => ({
      type: "row",
      pieces: [{ text: `${entry.count} ${entry.name}` }],
      tone: remembered ? "remembered" : "neutral",
    }));
  });
};
```

The manifest needs `reads: [inventory]`.

- **You hand it** the memory of the picture before, a key, the list as it reads now, and when it was read. The key is what says which part of the list is in sight, with `null` for what does not read.
- **You get** the `memory` to keep, and the `places` to show. Each has `entry`, `place`, `readAt` and `remembered`.
- **Something old is shown only while the list has surely not moved:** the key is the same, at least one place reads as before and none otherwise, and the entries would fit at no other place of the list.
- **A fifth argument changes how lists are compared:** `same(now, before)`; `complete(now, before)`, which fills an entry that reads in part; `shifts`, by how many places the list can scroll; and `unknownDiffers: true`, for which a key that does not read counts as a change.
- **`covered.unmoved(memory, key, picture, rule)`** only asks whether the list has moved. **`covered.pairs(memory.places, picture)`** lists the entries that read in both.

### Places in the shop's window

`shopWindow` has the numbers of the window of a player's shop, in pixels of the game's interface. `state.areas` says where the window is and how large such a pixel is. This draws a line beside the third row:

```js
export default (leafpeek) => {
  const { firstRow, pitch } = leafpeek.helpers.shopWindow;

  leafpeek.draw(({ areas, values }) => {
    const window = areas.player_shop;
    if (!window || !values.player_shop?.visible) return [];
    const x = window.x + firstRow.x * window.scale;
    const y = window.y + (firstRow.y + 2 * pitch) * window.scale;
    return [{ shape: "line", x1: x, y1: y, x2: x, y2: y + firstRow.height * window.scale, tone: "good" }];
  });
};
```

The manifest needs `reads: [player_shop]`.

- **`rows`** is 6, how many are in sight at once. **`pitch`** is from the top of one row to the top of the next. **`scrollEnd`** is the `scroll_position` of a list scrolled to its end.
- **`hoveredPoints(place)`** gives the two points where the mouse can be while a description shows, from the `place` of an entry in `state.values.descriptions`. They are in pixels of `state.areas.descriptions`.

### Whether a look is new

While the game stands still, a browser sends its last picture again. `read_at` goes on then, though nobody looked anew. `lookedAt(state, name)` is when a value was last read in a new look, or `null` when it never was. This counts each look at a shop once:

```js
export default (leafpeek) => {
  let last = null;
  let looks = 0;

  leafpeek.draw((state) => {
    const looked = leafpeek.helpers.lookedAt(state, "player_shop");
    if (looked !== null && looked !== last) looks += 1;
    last = looked;
    return [{ type: "stat", label: "Looks at the shop", value: { number: looks } }];
  });
};
```

The manifest needs `reads: [player_shop]`.

### The world and the channel in words

```js
export default (leafpeek) => {
  let world = null;
  let text = "";

  leafpeek.on("whereabouts_changed", ({ data }) => {
    text = leafpeek.helpers.whereaboutsInWords(data, world);
    world = data.server;
  });
  leafpeek.draw(() => [text && { type: "notice", text }]);
};
```

The manifest needs `events: [whereabouts_changed]` and `reads: []`.

It says `world Windia, channel 3`, and `channel 5` when only the channel is another one. The second argument is the world that was known before.

### Names of players

```js
export default (leafpeek) => {
  const { sameName, compareLetters } = leafpeek.helpers;
  let seller = null; // the last one that read

  leafpeek.draw(({ values }) => {
    if (!values.player_shop?.visible) return [];
    const shop = values.player_shop.value;
    if (shop.seller) seller = shop.seller;
    else if (seller && compareLetters(seller, shop.seller_letters).against.length > 0) seller = null; // it is somebody else's shop
    const own = sameName(seller, values.character_name_folded?.value);
    return [{ type: "notice", text: own === null ? "Whose shop is this?" : own ? "Your own shop" : "Somebody else's shop" }];
  });
};
```

The manifest needs `reads: [player_shop]`.

- **`sameName(one, other)`** takes a capital I and a small l for the same letter, since the status bar draws them alike. It is `null` when a name is missing.
- **`compareLetters(name, letters)`** is for a seller's name of which a part is covered. `player_shop.seller_letters` has the letters that still read. It gives the places in the name, from 0, that `agree`, and those that they are `against`. One letter against a
  name is enough to rule it out. Letters that agree prove little, since many names have an `e` in the same place.
- **Names are other players' own.** Never write one into the log or into a report.

## Writing one

**From version 0.4 on a plugin speaks LeafPeek's messages itself,** in any language: one JSON object a line, as ["In another language"](#in-another-language) says. [for-developers.md](for-developers.md#as-a-plugin) has a whole one of 15 lines.

**The kit for Python (`from leafpeek.plugin import …`) belongs to version 0.3** and does not come with 0.4: LeafPeek is no Python package any more. This page still shows most things with it, since each part, setting and limit is the same in the messages. `state.values` in an example is `values` in the message `state`, `Row(…)` is `{"type": "row", …}`, and so on.

A plugin is a folder with two files. The folder's name is the plugin's: 1 to 40 of the letters `a` to `z`, digits, `_` and `-`, such as `kill-counter`. LeafPeek
leaves out a plugin with any other name, with a line in the log saying why. `plugin.yaml`:

```yaml
title: Kill Counter
short_title: Kills               # optional: its name in the dock, at most 16 letters
command: [python, main.py]       # "python" is the player's own: python3 on a Mac, python.exe on Windows; any other program works too
events: [exp_received]           # what it is told about (docs/design.md, sections 7.5 and 8)
reads: []                        # which panels of the game it takes values from ("What your plugin reads", below)
on: true                         # whether it starts with LeafPeek the first time; this is the default
settings:                        # optional: what the player can change (below)
  kills_counted: {type: integer, default: 10, minimum: 1, maximum: 100, description: Kills whose EXP is added up.}
```

A `level_up` told from the EXP while the level could not be read can turn out false. A later `value_changed` whose level is
lower then undoes it (design 8.1); no other event says so. A plugin that keeps a count of level-ups takes one off then.

**Which events a plugin gets** depends on when it starts:

- **On when LeafPeek starts**: every event it asked for, from the first picture on, however long its program takes to start. An
  event's `time` can therefore be earlier than the moment the plugin started.
- **Turned on later**: those from its start on. Nothing from before is sent.
- **Started again after a crash, or after a start that failed**: those from its new start on. What happened in between is not sent, but for a plugin that runs shut in: that one gets it.

In every case the first `state` holds all the values that were read so far, and its `picture_time` is not `None` while the game is being read. So a plugin
that needs to know where things stand reads the state, and does not wait for `stint_started` or `game_window_found`. The limits on
events that wait for a slow plugin are in docs/design.md, section 7.6.
The values of a panel that nobody needed before come with the next picture after your plugin starts.

`title` is text of 1 to 40 letters, of which at least one can be seen, without a line break or a hidden sign, such as one that turns the writing direction. It may not be `LeafPeek` or the title of a plugin that comes with
LeafPeek, whatever its capitals and spaces. `short_title` keeps to the same, and may not be such a plugin's short title either. On the overlay your plugin's title has the word "file" before it, since it did not come with
LeafPeek, and the settings window says "Loaded from a file"; there is no button "Report issue" for it. When two plugins from files have the same title, each is shown with its name behind it, and a short title that two have is left out.

`command` and `events` are lists of words; a `plugin.yaml` that breaks this, or cannot be read, leaves its
plugin out, with a line in the log saying why. `short_title` is optional; one that is not text, is over 16 letters or breaks the rules above is left out
(the chip then shows the title, cut to fit), with a line in the log, and the plugin still loads.

`main.py`, drawn with UI parts and tones:

```python
from leafpeek.plugin import Button, Cell, Input, Notice, Outline, Plugin, Row, Stat, Table

plugin, kills, shown = Plugin(), [], {"first": 0, "note": ""}

@plugin.on("exp_received")
def gained(event):
    kills.append(event.data["amount"])

def reset():
    kills.clear()
    shown["first"] = 0

@plugin.draw                     # several times a second
def draw(state):
    place = state.areas.get("exp_text")
    recent = sum(kills[-plugin.settings["kills_counted"]:])
    newest = kills[::-1][shown["first"]:shown["first"] + 5]     # the page of the table shown now
    return [Stat("Kills", Cell(number=len(kills), note=f"{recent:,} EXP from the last ones"), tone="good"),
            Row(Button("Reset", reset), tone="bad"),
            Table(["Kill", "EXP"], [[len(kills) - shown["first"] - n, amount] for n, amount in enumerate(newest)], title="Latest kills",
                  id="latest", total=len(kills), offset=shown["first"], page=lambda first: shown.update(first=min(first, len(kills)))),
            Input("note", "Save", lambda text: shown.update(note=text), placeholder="A note for this session"),
            Notice(f"Note: {shown['note']}" if shown["note"] else "Gain some EXP to count kills."),
            *([Outline(place.x, place.y, place.width, place.height, tone="good")] if place else [])]

plugin.run()
```

- **UI parts** are the plugin's panel: a stat, a row of buttons, a table, a box to type in and a notice here; the next section
  lists them all. The host decides where the panel goes, and the player can move it. A part names a **tone** (what a state
  means, such as `good` or `bad`), never a colour: LeafPeek gives every tone its colour, and a symbol beside it, from its
  shared look (`leafpeek.look`, docs/look.md), so green means the same in every plugin.
- **Actions.** A button's action is called when it is clicked, an `Input`'s with the text typed, and a paged `Table`'s `page`
  with the row the player asked to start from; after each, the plugin draws again. No two things that can be clicked, typed in
  or paged may share an id (a button's id is its text unless given), and a plugin can have 30 buttons in rows.
- **`Outline`, `Label` and `Line`** are placed on the game's picture, in its pixels, with a tone. A `Label` with
  `style="chip"` is filled with its tone's colour. A shape may name a colour the game itself uses (`colour=`, and a chip's
  `background=`) instead of a tone, never both.
- `plugin.leafpeek_version` is the version of LeafPeek running it, so a plugin can leave out a part an older LeafPeek
  does not know.

The same plugin as it was written before UI parts, with rows and `Box`, still works unchanged:

```python
from leafpeek.plugin import Box, Button, Plugin, Row

plugin, kills = Plugin(), []

@plugin.on("exp_received")
def gained(event):
    kills.append(event.data["amount"])

@plugin.draw                     # several times a second
def draw(state):
    place = state.areas.get("exp_text")
    recent = sum(kills[-plugin.settings["kills_counted"]:])
    return [Row(f"{len(kills)} kills, {recent} EXP from the last ones"), Row(Button("Reset", kills.clear)),
            *([Box(place.x, place.y, place.width, place.height)] if place else [])]

plugin.run()
```

- **Rows** (`Row(...)`, with an optional `colour`) are drawn monospaced, so columns padded with spaces line up. LeafPeek
  turns their colours into tones where it can (`#ff5050` is `bad`, the yellow default `neutral`, the greens `good`) and keeps
  any other colour as it is. `Row(..., tone=, mark=, mono=, wrap=)` is the typed row part instead; it takes no `colour`. With `wrap=True` a
  row too long for one line of a card is drawn on as many lines as it needs, broken at spaces (a word longer than a whole
  line between letters, and a button moved whole to the next line), instead of being cut with "…"; each line counts toward
  the card's 14. Leave it off for rows lined up with spaces. Without `wrap`, a row too wide for its card on the overlay keeps its
  buttons whole and cuts its texts: the first that does not fit ends in "…", which stands for the texts after it too. Where not
  even the buttons fit, the row ends in "…" at the first that does not.
- **`Box` and `Text`** are drawn as an `Outline` and a `Label`, their colours turned into tones in the same way. A `Text`
  can have a `background`, a colour drawn solid behind it; it is then a chip in its own two colours.
- A value is current when it was accepted from the newest picture: `state.picture_time is not None and value.read_at >=
  state.picture_time`. `value.visible` says only that it was read there; a value that was read but refused is visible too, and what you
  get is then the older one. `picture_time` is `None` when no picture arrives, and from a LeafPeek from before it was added.
- `state.looked_at("player_shop")` is when a value was last read in a new look at the game. A browser's share sends its last picture again
  while the game stands still; the value is then read again and its `read_at` moves, but two such readings do not confirm each other. Use it
  in place of `read_at` when a plugin believes a reading only once two pictures agree. It rests on `state.new_picture_time`, when the
  newest picture was taken that was not sent again; from a LeafPeek from before it was added that is `None`, and `looked_at` gives `read_at`.
- `state.values["level"].value` is a value, and `state.areas` says where each is read. `plugin.data_folder` is for the plugin's own files, and `@plugin.on_start` and `@plugin.on_end` are for reading and saving them.
- `character_name_folded` is the value that identifies the character: a new stint starts when it changes. `character_name` is missing for a name with a capital I or a lowercase l, and so is the `character_name` of that stint's `stint_ended`. A plugin that keeps something for each character goes by the folded name in `state.values`. Two characters whose names differ only in those letters have the same one.
- `same_name(name, folded)` tells whether a name read with capital I and lowercase l told apart, such as a player shop's seller, is the same as `character_name_folded`, which writes every capital I as a lowercase l. It is how the built-in plugins tell the player's own shop; it gives None when either name is missing.
- `leafpeek.helpers.covered` keeps a plugin's own memory of a list it is given, such as a shop's rows, so that a place the mouse covers
  now can be shown as it was read before: `remember(memory, key, places, read_at, same)` gives each place, with when it was last read
  and whether it comes from the memory, and the memory to keep; `unmoved` is its rule (the list has surely not moved). The memory is
  the plugin's, not the game state's, which keeps whole values only (design 7.3). A key field unknown on either side is no
  difference, so with the scroll bar unread a scroll whose rows happen to match is not caught: show what comes from it as
  remembered, with its age, as the Debugger does (in violet). A plugin that cannot mark it passes `unknown_differs=True`, so that
  a key field unread in either picture, or in both, counts as a move; the Market Analyzer does, since its price labels are unmarked.
- `leafpeek.helpers.RememberedShop` does the same for an open player's shop, whose list turns whole pages, by a stricter rule: it knows each page seen
  since the shop was opened, and shows nothing old while it is in doubt which page or shop is in sight.

  **Give it every state,** those without a shop too. Only so does it learn that a shop was closed. After more than 2 seconds without a state it hides the old
  rows until one reads as it did before.

  ```python
  shop = RememberedShop()  # one for the plugin
  shop.follow(state)
  for row in shop.rows:    # the places of the list, from the top
      row.entry, row.read_at, row.remembered, row.covered_since, row.left, row.by_bar
  ```

  `entry` is the row as the reader gave it, or `None` where nothing is known. A `remembered` one was last read at `read_at`, and is covered since
  `covered_since`: show it as such. With `left` its page was left, or can have been, since it was read, so mark it at once: within a minute one row that reads as
  before brings back its whole page, and another row of it can have changed meanwhile. A row that was read without the seller's name, or that is shown while the name is covered, says
  `left` too: it is known only by the shop's title and a row, and another shop can have both. Where that is not enough, show such a shop's rows only while they read, as the Market Analyzer does.

  `by_bar` says that the scroll bar named the row's page when it was read. Without it only the rows beside it said which page that was, and a page not seen before can look alike. The Market Analyzer's labels on the game,
  which cannot be marked as old, take only rows with `by_bar` and without `left`, and only while the bar reads.

  `shop.moved_from` is the first place, from 0, whose remembered row the open description took away in the last picture, since it names another item: a row was taken out or put in while it was covered. `RememberedShop` has forgotten the
  covered rows from there on, and every other page. A plugin with a memory of its own must do the same. `shop.under_mouse` is the place of the row whose description is open, where that is certain. Where the description is at the picture's edge, both wait for a second picture. Both are `None` otherwise.

  **It is for showing only.** What a plugin stores or counts must come from `state.values`, since a covered row can have changed. The Market Analyzer's web page and the Debugger use it.

  **`shop.page` is good for telling pages apart, and for nothing else.** It is `top`, `bottom`, the scroll bar's place between them, or `None` while not known. Do not count or
  sort by it, and do not keep it for another visit: once the list changes, the same name can mean another page. `shop.pages` is how many there are, or `None`.
- `leafpeek.helpers.ShopSlots` gives each row of the open player's shop its true place in the shop, 7 to 12 on the second page: call `follow(state)` with
  every state, then `text(k)` or `spot(k)` for row k of the picture, from 0. `7?` is likely only, and `?+1` a row whose page is not known (design section 8).
  `page_text()` says the page, and `length` how many of the picture's rows can be rows of the list: covered empty places look like more.
- `leafpeek.helpers.Presence` says whether the player is there, from what the game shows: make one with a time, give it each event (`hear`) and each state
  (`see`), and `away_since` is the time of the last sign once there was none for two minutes, else None. For `item_gained`, `mesos_gained`, `exp_received`,
  `item_not_in_table`, `exp_progress`, `stint_started`, `game_window_found` and `capture_resumed`, name the events in your `plugin.yaml`.
- `leafpeek.helpers.Stretches` holds time that does not count, each second once: `add(start, end)`, or `begin(reason, time)` and `end(reason, time)`.
  `RateTracker(left_out=stretches)` leaves it out of a rate, which stands still while a stretch goes on.
- `state.values["inventory_part"].value` says which part of the open inventory's tab is in sight, by its scroll bar: `"whole"` when all of it is, else a number that grows as the player scrolls down, 15 at the top and 166 at the end.
  While the bar is covered it is not read, and the last value stays with an older `read_at`.
- In `state.values["inventory"].value["slots"]`, a slot that is neither `empty` nor named says in `covered` whether the mouse covers it: `True` when
  the pointer's hand is over it, `False` when it is in plain view but LeafPeek could not name its item, and `None` when neither is
  certain (under a description's box, for example). For every other slot it is `None`. `False` does not mean that LeafPeek does not know the
  item: in a browser's pictures, a known item can also stay unnamed under a cooldown's dark band, or when it looks too much like another item.
- **An item that looks exactly like others** (Glowing Dust and Glowing Pollen) has no `name`, but `could_be` with every name it can have, and its `count`. For every other slot `could_be` is empty.
  Do not take one of the names without asking: Party Quester waits until the mouse is on the item, whose description then gives the slot its `name`.
- `state.values["equipment_numbers"].value` has one entry for each description in the picture, the item under the mouse first: a piece of
  equipment's `stats` (each with `name`, `total` and `added`) and `enhancements`, the scrolls it can still take. They are given also when the
  item's name, or the word after Type or Attack Speed, could not be read, where `descriptions` gives no stats or nothing at all; `name`,
  `improved`, `gender` and `type` are then `None`. `stats` is `None` when any number did not read, and for an item without stats. So check
  `stats` before using an entry, and use `descriptions` when you need to know the item.
- `state.values["server"].value` is the world the player chose at login, `"Windia"` or `"Zenith"`. It is read on "Select a world/channel" and kept through play, so its `visible` is always `False`, and `read_at` is from before the game: go by its
  being there. It is missing when LeafPeek was started after the login, at a window size where that screen is not known ([compatibility.md](compatibility.md)), for a world that LeafPeek does not know, and whenever it could be another one by now.
  It stays when the character changes.
- `state.values["channel"].value` is the channel, a whole number from 1. It comes from the login, and from the game's window "Change Channel" whenever the player opens it; `visible` is `True` only while that window shows it, and not while the mouse is over another channel's button there. **It is absent after each change of channel until the player opens that window again,**
  and whenever the channel could have changed: after the Cash Shop, a minimized game, a portal inside one map, a death that leads back to the same town, or a change of map while no map name reads. So a plugin must do without it.
- The event `whereabouts_changed` tells when the world or the channel became known, changed or was lost, with `server` and `channel` (`None` when lost). A portal that keeps both gives none. `leafpeek.helpers.whereabouts.said(event.data, world)` puts it in words.
  `since` is the time, on the clock of `state.now` and `read_at`, from which on the character was on this channel for certain: what your plugin noted after it was on that channel too. It is `None` when the channel is not known, and after a login.
- In `equipment_numbers`, `mouse` of the first entry is where the mouse points, x and y in the reader's area in pixels of the interface, or `None` when the
  pointer's hand was not found where the description puts it, and always from a browser's pictures. Missing from an older LeafPeek.
- In both `descriptions` and `equipment_numbers`, `at_edge` is `True` when the game may have moved the description away from the mouse,
  because its box, or the worn item's box beside it, reaches near the picture's right or bottom edge. Do not work out where the mouse is from
  its `place` then. The worn item's own entry says it of its own box alone.
- In `state.values["shop"].value` and `state.values["player_shop"].value`, a row that could not be read is `None`, and `covered` says why. It has
  one entry for each row: for `player_shop` those of `rows`, for `shop` those of `stock` and then those of `own`. `True` means that something
  (the pointer's hand, a description, another window) certainly lies over the row, `False` that the row is certainly in plain view but LeafPeek
  could not read it, and `None` that neither is certain, or that the row was read. A value from an older LeafPeek has no `covered`.
- `state.values["player_shop"].value` also has `price_end_covered`, one entry for each of `rows`. It is `True` for a row that was read although something certainly
  lies over the end of its price, the letters "esos" (all digits are in sight then), and `False` for every other row, also for one that was not read. To count
  the rows that something lies over, count the `True` in both lists: no row has it in both. A value from an older LeafPeek has no `price_end_covered`.
- It also has `text_in_view`, one entry for each of `rows`, read or not. It is `True` where the row's name and price read as text and nothing but the pointer's hand lies over either line, not even over its empty end, so no window reaches over them. In a browser's pictures the hand is found only beside the counts, so there it makes the entry `False`. A row can read
  and have `False` there, and one can have `True` and be `None`, as when only its count does not read. A value from an older LeafPeek has no `text_in_view`.
- `state.values["player_shop"].value` also has `own_open`, which means something only in the player's own shop: `True` when the shop is open, `False` while it is being stocked, by the
  button "Open Store". It is `None` when the button cannot be read, and in another player's shop. While the mouse lights or presses the button, it is `None`, or, from a browser, also `False`: the shop is not open yet then. Do not tell by it whose shop it is: compare the seller
  with the character's name. A value from an older LeafPeek has no `own_open`.
- It also has `buy_item`: `True` where the button "BUY ITEM" is seen, which only another player's shop has. `False` says nothing: something can lie over the button, and the mouse on it lights it, which does not count as seen. It tells of its own picture alone. Before and after, the player's own shop can
  have stood there. A value from an older LeafPeek has no `buy_item`.
- Three more of its entries tell of a seller's name that does not read. A value from an older LeafPeek has none of them.
  - `seller_unread`: `"covered"` where something lies over the name, `"in_view"` where nothing does, as with a name that the game cuts off, and `None` where it reads.
  - `seller_letters`: the letters that are whole, each with the column in which it begins, such as `[["a", 12], ["b", 18]]`. They are a part of another player's name: do not write them into a log, and do not guess a name from them.
  - `seller_info`: `True` where the shop's button "SELLER INFO" is seen and LeafPeek can read the window that it opens from this kind of picture. So it is always `False` from a browser.
- The game's window "Character Info" is in the picture while `state.areas` has `character_info`. It is looked for only beside a player's shop, and not in a browser's pictures. Its value `state.values["character_info"]` counts only while it is `visible`:
  - `answer`: `"same"` where the name in the window is proved to be the shop's seller, `"other"` where it is another one, `"not_enough"` where too little of it can be seen, and `"in_part"` where the window is there and cannot be read, as when something covers a part of it, or when there are two.
  - `seller`: the name, with `"same"` alone. The name of another player is never given out.
  - It speaks of its own picture. A window that was open before the shop can be that of a player with a name much alike, so the Market Analyzer takes the name only when it saw the shop without the window first, and in two new pictures in a row.
- `set_aside(path, companions=())` moves a damaged file of the plugin's own to `<name>-damaged<ending>` beside it (or `-damaged-2`, and so on), never replacing a file, and returns where it went; `companions` are endings of files that belong with it, such as `-journal` for an SQLite database. The built-in plugins keep their damaged files this way.

- The game's window "To sell" is open while `state.areas` has `to_sell`. Its value `state.values["to_sell"]` counts only while it is `visible`: LeafPeek keeps the last one after the window has closed, as it does every value. The window opens when the player lets go of an item over their own shop. The game does not write which item it is for (see `dragged_item`), and LeafPeek does not read the numbers typed there.
  - `bundle`: `True` while the box "SELL IN A BUNDLE" is ticked, `False` while it is not, `None` while the pointer covers the words that tell it.
  - `room`: how many pixels of the game's interface there are to the right of the window and below it.
  - Where the window is: `state.areas["to_sell"]`. A window partly outside the picture, at its left or upper edge, has an area with the reason `off_screen`, and its value is not `visible`.
  - From a browser's screen sharing it is read only with the interface at double size, and not beside another player's shop. LeafPeek 0.3 and older do not have it.

- `state.values["dragged_item"]` tells, while the inventory is open and a player's shop is in sight, what can be known of an item that the player drags out of it. Slots are counted row by row from 0.
  - `hand`: the form of the pointer's hand, such as `"closed"`, the only one that drags. `mouse`: the slot it points at, or `None`. `tab`, and `part`, which is `inventory_part` as text.
  - `fits`: while the hand is closed, each slot whose item can be the one drawn at the hand, with its `picture`. More than one can fit: a dragged Red Potion can also be an Orange Potion. `unknown`: the slots of which that is not known, since something lies over them, or they have a cooldown.
  - `description`: whether an item's description is open. Then nothing is said of a dragged item, and `described` is the picture of the item in that description.
  - A picture is a text of 18 rows with 28 pixels each, every pixel with 6 hexadecimal digits for blue, green and red, or `------` where a slot shows no item.
  - One state alone does not tell which item is dragged. The Market Analyzer follows several, by the rule in docs/design.md (12.5).
  - `near`: `True` where the colours are only near the game's, as from a browser. Two pictures of one item then differ a little, so compare them by how far they are off in the mean. More slots fit there, since items that differ in colour alone fit each other.
  - `at_description`: from a browser, whether the mouse is where the open description puts it. `None` without a description or without a hand, and in LeafPeek's own capture, where `mouse` in `equipment_numbers` says it. A description at the picture's edge does not stand beside the mouse, so there it can be `False` though all is well.
  - From a browser's screen sharing it is read only with the interface at double size, and not beside another player's shop. `hand` is then `None` for any hand but a closed one while no description is open. LeafPeek 0.3 and older do not have it.

## What your plugin reads

LeafPeek always reads the status bar, the minimap and the window "Change Channel". It reads the other panels only while a plugin that is on needs them. `reads` in `plugin.yaml` says which ones yours needs.
**Your plugin gets the values of those panels and of no other,** also while another plugin has more read:

```yaml
reads: [player_shop, descriptions]
```

| Panel | Values | Events that are told from it |
|---|---|---|
| `status_bar` (always read) | `level`, `exp`, `exp_percent`, `exp_format` (how the game writes the EXP), `hp`, `hp_max`, `mp`, `mp_max`, `job`, `character_name`, `character_name_folded` | `exp_progress`, `level_up`, `died`, `revived` and `stint_started`, among others |
| `minimap` (always read) | `map`, `minimap_edge`, `minimap_bottom` (where it ends below) | `value_changed:map` |
| `change_channel` (always read): the window "Change Channel" | `channel_window`, what the open window shows; take `server` and `channel` instead, which are kept while they can be right | `whereabouts_changed` |
| `gain_messages` | `gain_lines`, `gain_unread` | `exp_received`, `mesos_gained`, `item_gained`, `item_not_in_table` |
| `shop`: an NPC's shop | `shop` | `new_item`, with `inventory`, `descriptions` and `gain_messages` |
| `player_shop` | `player_shop` | |
| `to_sell`: the window "To sell", in which a player sets a price for their own shop | `to_sell` | |
| `character_info`: the window "Character Info", beside a player's shop | `character_info` | |
| `dragged_item`: the item that the player drags out of the inventory | `dragged_item` | |
| `inventory` | `inventory`, `inventory_part` | `new_item`, as above |
| `descriptions`: item descriptions | `descriptions`, `equipment_numbers` | `new_item`, as above |

- **A value of a panel that you do not name** is not in `state.values`, and its parts that do not read are not in `state.unread`. It is as if the panel had never been read. LeafPeek 0.4.0 and earlier passed on whatever was read for any plugin.
- **An event brings its panels to be read,** and not to your plugin: with `events: [mesos_gained]` and no `gain_messages` in `reads` you get the event, and no `gain_lines`. Name what you take from `state.values` and `state.unread`.
- **`reads: []`** is for a plugin that needs nothing but its events, the status bar and the minimap. **`reads: all`** is for one that uses everything.
- **Without the line everything is read** while your plugin is on, and your plugin gets all of it, so a plugin from before it misses nothing. The same holds for a name that LeafPeek does not know. The log and the web page's Overview then say so, by your plugin's name.
- **Items in the inventory get their names** from NPC shops and descriptions, where a picture does not come with LeafPeek. A plugin that goes by those names also names `shop` and `descriptions`, as the Progression Tracker does.
- **The map is read during announcements too.** While one runs across the top of the game, `map`, `minimap_edge` and `minimap_bottom` stay as they are, and a map that the player comes to is told as always. A minimized minimap has no name then, and in a browser's pictures the minimap is not found.
- **You still know that a window is open.** `state.areas` has the place of each open panel, named or not. The `reason` of an area whose panel nobody needs is `not_needed`; where another plugin has it read, `reason` says how that went. Either way `state.values` has nothing of a panel that you do not name.
- **The world and the channel are always read.** `server`, `channel` and the event `whereabouts_changed` come from the screen before the game and from the window "Change Channel", so `reads` need not name anything for them.
- **A panel that you forgot to name** is missing at once, whichever other plugins are on.

## Problems, and their end

- **`problem`** says in `event.data["text"]` that something is wrong, such as that no pictures arrive.
- **`problem_ended`** (new in 0.2.0) says that a problem no longer holds, with the same `text`. So far only the one about UI Size has an end: the game's interface is drawn at a size that LeafPeek does not read,
  told after 20 such pictures and ended when the status bar reads again, the picture's size changes, or the game's window is gone or minimised.
- **`event.data.get("panel")`** names the panel that a problem is about, here `status_bar`, and is missing for all others. LeafPeek tells the player of such a problem itself, at that panel, so a plugin need not.
- **A plugin gets only the events it names,** so one from 0.1.0 that asks for `problem` alone goes on as before: it gets that text and no end.

## Parts that do not read

`state.unread` names each part of the last picture that a reader looked at and could not read, so that a plugin can say which one it is. It is empty where all reads, and from an older
LeafPeek.

```python
for one in state.unread:
    if (one.reader, one.part) == ("descriptions", "stat"):
        print(one.code, one.facts.get("stat"))      # value_unread Knockback Chance
```

- `reader`, `part` and `code` say what failed and how. `facts` holds whole numbers and words of LeafPeek's own lists, **never text read from the game**.
- `place` is x, y, width and height in the picture's pixels, or `None`.
- **For showing only.** It changes no value: go by `state.values` for what was read.
- **A browser can send parts of a picture.** What was said of a panel that was not looked for stays, as long as its place is known. A `box` has none, so it is said only by a picture that looked.
- **More codes will come.** Say something general for one you do not know.
- **To see them,** turn on the Debugger, which is off at first: Run on its page of the web page, or Start in the overlay's settings window. It outlines each part, also those of your own reader, and says its part, code and facts. It leaves out what the host could not draw, such as a place farther than 20,000 pixels from 0, and says how many.

**The item descriptions** (`descriptions`). The fact `box` is 1 for the item under the mouse, 2 for the worn one beside it.

| Part | Codes | Facts |
|---|---|---|
| `box`: nothing of a description reads | `covered`: the pointer lies on the dot where its name begins. `no_dot`: there is no dot, as with a name on two lines. `gave_up`: too many places look like a box, so it is not known whether one is open. `normal_size`: a browser's picture with the interface at its normal size | `box`, with the first two |
| `name` | `covered`: the pointer lies on it. `no_ink`, `letters_unread`, `several_texts`, `no_such_item`, `wrong_colour`. `end_hidden`: it reads, but something right after it may hide another word, or the picture ends there | |
| `stat`: one line | `label_unread`, `no_value`, `value_unread`, `change_unread`, `sum_differs`. `word_unread`: the word after Type or Attack Speed, which the numbers do without | `line`, `lines`, `read` (how many lines read), `stat` (its name, where that read) |
| `stats`: the lines together | `no_type`, `no_last_line`: every line found reads, and the first or the last that every description has is not among them. With `no_last_line` nobody knows which lines are missing, so do not name one | `lines`, `read` |
| `requirement` | `unread` | `need`: `level`, `str`, `dex`, `int`, `luk` or `fame` |
| `jobs` | `unread` | |

**The status bar** has the part `bar` with the code `another_scale`, from the reader `level_badge`: the game draws its interface at a size that LeafPeek does not read, as under UI Size Default
in most windows taller than 768 pixels (not where Default gives exactly double size, [compatibility.md](compatibility.md)). It has no facts and no place. It is there from the first such picture; LeafPeek's own sentence waits 5 seconds.

**A player's shop** (`player_shop`) has the part `row`, with `covered`, `in_view` or `perhaps_covered`, as `covered` in its value says. Facts: `row` from 1, and how far it came: `name` (`read`,
`not_read`, `not_known`: letters that no item has, or that several items can have), `price` (`read`, `not_read`) and `count` (`not_read`).
It has the part `window` with the code `coin_hidden` where the shop does not read because something lies over its coin, by which it is found, while its button "SELLER INFO" or an arrow of its scroll bar still stands where it was in the picture before. The shop has not been closed then. It has no facts and no place.

## UI parts

What a plugin's panel and drawings may hold. The Python kit (`leafpeek.plugin`) makes each of them, and checks its fields
when it is made, so a mistake raises where it is made; a plugin in another language sends the JSON described here (see
"In another language"). The overlay draws every part in the plugin's card: a table shows
its first 8 rows and "N more rows", a section its title and its parts unless folded, and a chart the line "Open the web page for the
chart"; it leaves `chips` and `input` to the web pages, since they need the keyboard or more room. A part type it does not know
shows as the line "Needs a newer LeafPeek".

**Parts for web pages alone.** A web page has more room than the overlay's card. A plugin that wants to show more there gives a second list
of parts, its web panel:

```python
@plugin.web_panel                # what web pages draw in place of the panel
def page(state):
    return [Input("search", "Search", search), Table(["Item", "Price"], rows())]
```

- **Who draws it:** the plugin's own page on LeafPeek's web page, in place of the panel. The overlay goes on drawing the panel, and so does the plugin's card on the
  Overview, unless the plugin gives that card itself (below).
- **When it is asked:** right after `draw`, with the same state, at every drawing. Keep what is slow to work out until something changes.
- **What it may hold:** parts, as in the panel, and no shapes. Clicks, typing and paging work as in the panel. No id may be in both.
- **What it counts for:** the limits below count all the lists of a drawing together.
- **Errors:** one in this function shows on the plugin's page, and the panel and the shapes are still drawn. One in `draw` shows in the panel,
  so on the overlay, and on the Overview, and the page still draws the web panel.

A plugin without one has its panel drawn everywhere. An older LeafPeek ignores the web panel and draws the panel.

A web page keeps what the player typed, opened or sorted while it finds the part again in the next drawing: a field or a table by its id, another part by its buttons' ids or its title, and one
without any of them by its kind and order. So parts may come and go above a field. Give a field the same id each time, and leave it in its section: one that goes, or moves to another section, is made anew.

**A field's id names what the field is for:** `price ann` for the price of Ann's shop, not `price`. The page takes a field with the same id for the same field. If `price` stands for Ann's shop in one drawing
and for Bob's in the next, what the player typed for Ann can stand in Bob's field, and be sent for Bob. The page prevents that only where the title of the section around the field has other words now, or the title
of the table without an id whose row holds it: then it makes the field anew, and what was typed is lost. It cannot tell while the title stays the same, while only a number in it changes (`Shop 1`, `Shop 2`), or where the field stands in no section.
So a section with a field keeps the words of its title too. A number that stands by itself may change: a text typed under `Ann (1)` stays when the title becomes `Ann (2)`.

Nothing jumps under the player's mouse if you always give the same parts in the same order, and an empty one rather than none.

**The plugin's card on the Overview.** The web page's Overview has a card for each plugin, which the player looks at for a second while playing. Without more it draws the
first stat or section of the panel, or else its first three parts. A plugin that knows better what matters gives a third list of parts:

```python
@plugin.overview                 # what the plugin's card on the Overview shows
def card(state):
    return [Stat("Kills", kills), Stat("Kills per hour", rate), Row("last one 8 s ago")]
```

- **Who draws it:** the Overview alone. These cards stand first there, before the core's own. The overlay and the plugin's own page do not draw it.
- **When it is asked:** last, after `draw` and the web panel, with the same state, at every drawing. It should change nothing that the plugin remembers.
- **What it may hold:** parts, and no shapes, no `When` and no `Explains`: "What is read" stands on the same page. The limits below count it with the other lists.
- **Ids:** an id may be in the card and also in the panel or the web panel, if it does the same there. So `Button("Pause", tracker.pause)` can be in both. A function made anew each time, such as a `lambda`,
  is not the same, and the choices of a `Chips` part never are. Within the card an id stands once.
- **Errors:** one in this function shows on the card alone. After one in `draw` the card shows that error and the function is not asked, since it would show old figures as if they were current.
- **Room:** a card always has room for 288 pixels of parts, the line about a problem of your plugin included, so that nothing below it moves while less than that is in it. It gets higher when more is in it.
  Always give the same parts in the same order: an empty row, or a stat with `–`, rather than none.
- **How it is laid out:** stats stand two beside two, and every other part takes the whole width. The columns of a table have fixed widths, 48% for the first and the rest shared by the others, whatever is in them,
  so use at most four. A long text wraps.

A plugin that gives none keeps the card made from its panel. An older LeafPeek ignores the list and draws that card too.

**Tones** (`TONES` in the kit):

| Field | Values | Default | Rule |
|---|---|---|---|
| `tone` | `good`, `bad`, `warning`, `unknown`, `remembered`, `info`, `neutral` | `neutral` (a notice: `info`) | the colour comes from LeafPeek's shared look |
| `strength` | 0 to 3 | 3 | only with `good` or `bad`; 0 is drawn neutral |
| `mark` | `auto`, `down` (▼), `up` (▲), `none` | `auto` | `auto` is the tone's own symbol (✓ ✕ ! ?; none for `info`, `neutral` and `remembered`) |

A mark is a field of every value, `row`, chart series and `label`, so colour is never the only sign. `down` and `up` are for
prices against the usual one: ▼ with `good`, ▲ with `bad`. `remembered` (something read before, not now) has no symbol: show
its age with a `time` value. Outlines and lines have no mark; put a `label` beside one that needs more than colour.

**Numbers.** Every number in a part must be finite and within ±9,007,199,254,740,991 (±(2^53 − 1)), the largest whole
numbers that JavaScript and Python's floats hold exactly. `true` and `false` are never numbers. Shapes keep their own rule:
places and sizes at most 20,000 pixels from 0.

**Values** (`Cell` in the kit; a plain `str` is text and an `int` or `float` a number) are what a table cell, a pair's right
side or a stat's figure holds. In JSON a value is a string or an object, whose fields may all be left out. What is drawn without one stands in round brackets:

<!-- The values below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->

| Field | What |
|---|---|
| `text` | text |
| `number` | a number, with thousands separators |
| `price` | a number from 0, of mesos, in a short form where space is tight (744K, 1.38M) and exact on hover |
| `price_range` | `[low, high]`, two numbers, of mesos: "744K – 1.38M" |
| `time` | a number from −62,135,596,800 to 253,402,300,799, a moment as UTC seconds since 1970, in the years 1 to 9999 |
| `button` | a `button`, whose click sends its `id` |
| `decimals` | a whole number from 0 to 3 (`0`), of a `number` |
| `approx` | `true` or `false` (`false`), puts `~` before a `price` or `price_range` |
| `time_form` | `clock` or `age` (`clock`), date and time in the player's time zone, or "53 s ago" |
| `spark` | 2 to 200 numbers, evenly spaced: a small line chart; `text` with it describes it |
| `unit` | text, short, after the figure |
| `note` | text, in a second line under it |
| `tone` | a tone (`neutral`) |
| `strength` | a whole number from 0 to 3 (`3`), only with the tones `good` and `bad`; 0 is drawn neutral |
| `mark` | a mark (`auto`) |
| `chip` | `true` or `false` (`false`), fills it with the tone's colour |
| `hint` | text, shown on hover |
| `item` | a whole number from 1, or text, in a table's cell with a `text` or `button`: the game's item it is about, by its ID or its exact name, to show the item's icon beside it |

<!-- End of the values. -->

A value holds at most one of `text`, `number`, `price`, `price_range`, `time` and `button`, and at least one of them or a
`spark`. Numbers and prices are written in English (United States) style, rounded half away from zero: 999,499 mesos is
999K, 999,500 is 1.00M, 1,225,000 is 1.23M. `tests/ui_parts/formats.json` holds the cases.

**An item's icon.** `{"text": "Red Potion", "item": "Red Potion"}`, or `Cell("Red Potion", item="Red Potion")` in the kit, asks for the
icon of the item. LeafPeek's web page and its overlay show it, in a place that every row of the column keeps, so nothing moves when it arrives. A table of so many
columns that the places would not fit in the overlay's card shows the text alone there.

| What `item` says | Which icon |
|---|---|
| an ID that LeafPeek knows | that item's |
| the name of one item | its icon |
| a name of several IDs that all have the same picture (both Red Potions) | that picture |
| a name of several IDs whose pictures differ (Leaf) | none: send the ID when you know it |
| an ID or a name that LeafPeek does not know | none, and it is not an error, since the game may be newer than LeafPeek's tables |

- The text always shows, with or without an icon: LeafPeek downloads an icon when it is first shown, and a player can turn icons off
  (the README, "What LeafPeek contacts"). A shortened name ("Horny Mushroo...") is not completed.
- `item` only names one of the game's items. It cannot make LeafPeek load a file or an address.
- An `item` anywhere but in a table's cell, or beside neither a text nor a button, is refused. A name counts among the drawing's letters.
- A LeafPeek from before `item` refuses a drawing that has it. For one that must run there, look at `plugin.leafpeek_version`.

**A part's tone** is drawn on the overlay and on web pages alike:

- `row`, `notice`: the text's or stripe's colour, and the mark.
- `stat`: the figure's colour and mark.
- `progress`: the mark before the label, and the colour of the label and of the filled part of the bar.
- A table's row: the mark once, before the first cell, and the colour of every cell.
- `pairs`, `section`, `table`, `chart` and `input`: a **sign**, once, and the tone's colour, where the table below says.

The sign is the tone's mark (✓ ✕ ! ?). `remembered` and `info` have no mark, so the word itself, "remembered" or "info", stands there
in small letters.

| Whole part | Where the sign is | What takes the colour |
|---|---|---|
| `pairs` | before the first label | every value; the labels keep their colour |
| `section` | before the title | the title |
| `table` with a `title` | before the title | the title |
| `table` without one | before the first column title | every column title |
| `chart` | before the title, or alone where there is none; on the overlay, before "Open the web page for the chart" | the title, or that line |
| `input` (web pages only) | before the field | the field's border |

- **The inner tone wins.** A value in pairs, a stat or a table's row that names a tone of its own keeps it, with its own mark.
- **`neutral` counts as none**, so a `neutral` value takes the tone of its pairs, stat or row.
- **A section, table or chart does not pass its tone on.** The rows, series and parts inside look as they do in one with no tone.
- **A toned input is not marked as wrong** for a screen reader, whatever its tone: the tone's word is read as the field's description.

**Parts.** Each is a JSON object with a `type`, and may have a `tone`. In square brackets are the fields that may be left out, in round ones what is drawn without them:

<!-- The parts below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->

| `type` | Kit | Fields |
|---|---|---|
| `row` | `Row` | `pieces`: a list of `piece`; [`mono`]: `true` or `false` (`false`), monospaced; [`wrap`]: `true` or `false` (`false`), drawn on as many lines as it needs; [`mark`]: a mark (`auto`) |
| `pairs` | `Pairs` | `pairs`: a list of `pair`, whose values are right-aligned |
| `stat` | `Stat` | `label`: text; `value`: a value, its `unit` and `note` show under the figure |
| `progress` | `Progress` | `label`: text; `fraction`: a number from 0 to 1 or `null` when not known; [`text`]: text |
| `notice` | `Notice` | `text`: text |
| `table` | `Table` | [`title`]: text; `columns`: 1 to 12 texts, their titles; `rows`: a list of `table_row`; [`sort`]: a `sort`; [`empty`]: text, shown when there are no rows; [`id`]: an id, of a paged table; [`total`]: a whole number from 0, of a paged table: the rows in all; [`offset`]: a whole number from 0, of a paged table: where the rows sent start |
| `section` | `Section` | `title`: text; `parts`: parts; [`folded`]: `true` or `false` (`false`) |
| `chart` | `Chart` | [`title`]: text; [`kind`]: `price` or `number` (`number`); [`unit`]: text; `series`: a list of `series`; [`band`]: a `band`, a shaded usual range; [`references`]: a list of `reference`, level lines; [`ranges`]: a list of `range`, a choice of time spans; [`range`]: a whole number from 0 (`0`), the one chosen at first, 0 for the first of `ranges`; [`end`]: a number, the moment from which the ranges count back; [`empty`]: text, shown when there is nothing to draw; [`clip`]: a `clip`, limits the value axis |
| `chips` | `Chips` | `choices`: a list of `choice`; [`chosen`]: an id, that of a choice |
| `input` | `Input` | `id`: an id; `button`: text; [`placeholder`]: text; [`value`]: text |

<!-- End of the parts. -->

**What stands inside them.** The kit has a class for some of these too:

<!-- The objects below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->

| What | Kit | Fields |
|---|---|---|
| `button`, in a value | `Button` | `text`: text; `id`: an id |
| `piece`, of a row |  | a `text_piece` or a `button_piece` |
| `text_piece`, of a row |  | `text`: text |
| `button_piece`, of a row | `Button` | `button`: text; `id`: an id |
| `pair`, in `pairs` |  | `label`: text; `value`: a value |
| `table_row`, of a table | `TableRow` | `cells`: values, one for each column; [`id`]: an id, a click on the row sends it; [`detail`]: parts, shown under the row when it is clicked, on web pages; [`tone`]: a tone (`neutral`) |
| `sort`, of a table |  | `column`: a whole number from 0, 0 for the first column; [`descending`]: `true` or `false` (`false`) |
| `series`, of a chart | `Series` | `name`: text; `points`: a list of `point`; [`style`]: `line` or `dots` (`line`); [`tone`]: a tone (`neutral`); [`mark`]: a mark (`auto`) |
| `point`, of a series |  | `[time, value]`, numbers |
| `band`, of a chart | `Band` | `name`: text; `points`: a list of `band_point` |
| `band_point`, of a band |  | `[time, low, high]`, numbers |
| `reference`, of a chart | `Reference` | `name`: text; `value`: a number; [`tone`]: a tone (`neutral`) |
| `range`, of a chart | `TimeRange` | `text`: text; `seconds`: a number above 0 or `null` for all of it |
| `clip`, of a chart |  | [`low`]: a number; [`high`]: a number |
| `choice`, of `chips` | `Choice` | `id`: an id; `text`: text; [`count`]: a number |
| `follows`, of a shape: what it moves with |  | a `follows_row` or a `follows_description` |
| `follows_row`, a row of a player's shop |  | `panel`: `"player_shop"`; `row`: a whole number from 0, among the rows in sight, 0 for the first; `read_at`: a number, that of the value that the shape was made from |
| `follows_description`, the description under the mouse |  | `panel`: `"descriptions"`; `read_at`: a number, that of the value that the shape was made from |

<!-- End of the objects. -->

- **Table rows** have one value per column. A row with an `id` sends a click with it; its `detail` is parts shown under it
  when clicked (on the web; the overlay shows no details).
- **A table too wide for its card** on the overlay keeps every column inside it. The widest columns give up room first, and a text
  that is cut ends in "…". A button in a cell stays whole while a column without one can still give up room. With 12 columns
  of words little more than a letter of each fits, so give the overlay few columns.
- **Paged tables.** The plugin pages a long table, so that only the rows shown travel: a paged table has an `id`, `total` (rows
  in all) and `offset` (where the rows sent start), with `offset` plus the rows sent at most `total`. A display shows a pager
  ("51–100 of 1,240"), and asking for another page sends the plugin a `page` message with the wanted offset; the plugin
  draws that page. Send it sorted, since a display does not sort a part of a table; an unpaged table is sorted by the display.
- **Charts.** A range counts its seconds back from `end`. A `clip` limits the value axis, so one mistyped price does not flatten the rest. Choosing a range
  sends nothing. The web page writes each reference's name beside the chart, at its line's height or as near as the other names
  allow. References of exactly one value share one name, with a figure they all end in written once: "Highest 45.82" and
  "Lowest 45.82" become "Highest and Lowest 45.82". A name longer than half the chart ends in "…", so keep names short.
- **Chips** send an ordinary click with the chosen id (the kit calls `Chips`' action with it). An **input**'s button, or
  Enter, sends an `input` message with the text; the overlay never draws an input, since that needs the keyboard.
- **Nesting.** Parts hold parts only in a `section` and in a table row's `detail`, at most 3 levels deep.

**Shapes on the game,** with the same brackets:

<!-- The shapes below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->

| Shape | Kit | Fields |
|---|---|---|
| `outline` | `Outline` | `x`: pixels; `y`: pixels; `width`: pixels; `height`: pixels; [`tone`]: a tone (`neutral`); [`thickness`]: a whole number from 1 to 2 (`1`), nothing between them; [`colour`]: a colour such as `#00ff00`, in place of a tone; [`follows`]: a `follows`, what it moves with: a row of a player's shop, or the description under the mouse |
| `label` | `Label` | `x`: pixels; `y`: pixels; `text`: text; [`tone`]: a tone (`neutral`); [`strength`]: a whole number from 0 to 3 (`3`), only with the tones `good` and `bad`; [`mark`]: a mark (`auto`); [`style`]: `plain` or `chip` (`plain`); [`size`]: pixels from 4 (`12`), how high its letters are; the overlay draws them at most 40 times the scale of the interface high; [`anchor`]: `top-left`, `top-right`, `bottom-left` or `bottom-right` (`top-left`); [`colour`]: a colour such as `#00ff00`, in place of a tone; [`background`]: a colour such as `#00ff00`, a chip's only; [`follows`]: a `follows`, as an outline's |
| `line` | `Line` | `x1`: pixels; `y1`: pixels; `x2`: pixels; `y2`: pixels; [`tone`]: a tone (`good`), unlike the other shapes, since a line without a colour was green before there were tones; [`thickness`]: a whole number from 1 to 2 (`1`); [`colour`]: a colour such as `#00ff00`, in place of a tone; [`follows`]: a `follows`, as an outline's |

<!-- End of the shapes. -->

`box` and `text`, the shapes from before, are still taken and drawn as an `outline` and a `label`. In Python a plugin may still
yield the overlay's own `Box`, `Text` and `Line` (from `leafpeek.overlay`); their other fields (a `thickness`, `dash`, `face`,
`weight`, `opacity` and the rest) are for LeafPeek's own drawing, and a plugin that sets one gets an error in its panel rather than a
shape drawn without it. For a thicker line or outline, or a tone, use the kit's `Line` and `Outline` above, whose `thickness` is part
of the protocol. The overlay draws a thickness of 1 or 2 as that many times the interface scale, and a `remembered` outline dashed.

**Shapes that go along.** Any shape may also have `follows`, which says what it belongs to. LeafPeek then moves it with each picture, also between two states, so
your plugin need not draw anew when a window is dragged or a list is scrolled. Two things can be followed:

| What | `follows` |
|---|---|
| a row of a player's shop | `{"panel": "player_shop", "row": 2, "read_at": 812.4}` |
| the description of the item under the mouse | `{"panel": "descriptions", "read_at": 812.4}` |

- **`row`** is the row's number among those in sight, from 0. **`read_at`** is that of the value in the state from which you made the shape.
- **Give the place where the shape belongs in that state.** LeafPeek moves it from there.
- **In doubt the shape is hidden,** so that no price stands beside the wrong item: when its row is gone, when another item's description stands there, or when nothing
  shows any more where the row went. It comes back when the row reads again. A shape made from a value that is more than 2 seconds old, and no longer the last, is hidden too.
- **Your plugin is not told** where its shape went, or that it is hidden.
- With LeafPeek 0.4.0 and earlier only LeafPeek's own plugins could use it: a drawing with `follows` was refused there. The kit for Python has no field for it; in another
  language it is a field of the shape.

**Limits.** They count the panel, the web panel and the card on the Overview together. A drawing beyond one is refused whole (see "In another language"):

<!-- The limits below are written by `cargo dev elements` from rust/types/src/ui/elements.json. -->

| Limit | Value | What counts |
|---|---|---|
| `shapes` | 2,000 | Shapes; and shapes and the pieces of rows without a `type` together, where a row with no pieces counts as one. |
| panel entries, `entries` | 1,500 | Parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges. A row without a `type` in `panel` counts as the row that it becomes. An entry of `explains` counts as many as its `of` has, and one when that is empty. |
| chart points, `points` | 4,000 | Each series point, each band's point and each spark number. |
| `letters` | 20,000 | Every text and id in the drawing: shapes, panel, web panel and overview together. A button's text and its id both count, so a `Button` with no `id` of its own, which sends its text again as its id, counts its text twice. |
| `ids` | 200 | Everything that can be clicked, typed in or paged. |
| buttons in rows, `buttons` | 30 | The buttons in `row` parts: each is a window of its own on the overlay. |
| one text, `one_text` | 500 letters | Every text but a button's. The kit cuts the text of an error that it shows in place of a list, and your plugin's log has all of it. |
| button text, `button_text` | 40 letters | A row's button, a value's `button`, an `input`'s `button`, a choice, and a chart's range. |
| one id, `one_id` | 500 letters | Its letters count among the letters of the drawing too. |
| `data` | 200,000 bytes | The drawing's `data`, written as JSON. The overlay never gets it. |

<!-- End of the limits. -->

They were measured: a drawing at every limit at once, written with letters outside the basic range (each 12 bytes in JSON) and
every id at its longest, is 992,282 bytes, under the 1 MB a message may be, and LeafPeek checks it in about 16 ms. Higher
limits went over 1 MB. Send large parts only when they are asked for, and page long tables. The drawing's `data` (at most
200,000 bytes as JSON) is sent in the same message, so it shares that 1 MB with the drawing: a drawing at every limit leaves
little room for it.

A message of any type, also one that LeafPeek does not know, may have about 359,000 of the signs `[`, `{` and `,` outside of its texts. No drawing within the limits
comes near. One with more is refused with "too much data" before it is read.

Ids counting as letters is new: before UI parts only texts were counted, so a drawing from before that was near 20,000
letters with buttons may now pass the limit.

A **letter** is one Unicode code point, as Python's `len` counts. In JavaScript count `[...text].length`, not `.length`, which
counts a letter outside the basic range (such as most emoji) twice.

### What the overlay takes

The host checks each drawing before it passes it on. The overlay is getting a check of its own, by the same description and with the same code, since a page in
the browser may send it anything. The function for it is there (`rust/types/src/ui/check/view.rs`), but the overlay does not call it yet.

It keeps to what `view` in `rust/types/src/ui/elements.json` says of each field: the least, the most, and what happens beyond. A mistake in one plugin's panel
or shapes costs only that plugin's drawing. A mistake beside the drawings, such as a scale of 100, refuses the whole view. A key that nobody listed is dropped.

Some things are stricter than for a plugin:

- **Only the new forms.** A row without a type, `box`, `text` and `follows` are refused, since the host has already turned them into other things. A row
  keeps a colour that is no tone's, which the host leaves in it. A row without a type inside a section or a `detail` is drawn as the line "Needs a newer
  LeafPeek", since the host passes it on as it came.
- **A title** of which nobody sees anything, or one with a hidden sign or a line break, refuses the view, and so does a hidden sign in a group's description. Such a short title counts as not there.
- **A label** is drawn at most 40 times the scale of the interface high. A larger one is made smaller.
- **No plugin is named `core`,** and a view in which one is gets refused.
- **All plugins together** have at most 3,000 shapes, 3,000 panel entries and 40,000 letters. The plugins are taken in their order until one goes beyond. That
  one, and each after it that draws something, is left out. What belongs to a hidden group counts too.

A view at every limit, 925,168 bytes, is checked in about 2.6 ms (a release build on the project's Mac, 2026-12-29).

## Settings

Each plugin, and the core, has a settings file that LeafPeek makes with the defaults the first time it starts, in the LeafPeek
folder (`~/LeafPeekData`, or the folder `LEAFPEEK_DATA` names): `settings/core.yaml` and `settings/plugins/<plugin's folder name>.yaml`.
Above each setting is a comment saying what it does, what it takes and its default. The player changes a value and saves; LeafPeek
takes the change in within about 3 seconds (once the file has stayed the same for two checks a second apart). A value it cannot use
is replaced by its default for this run (the message quotes at most 100 letters of it), and a file it cannot read (a YAML mistake, or a value YAML cannot build, such as the date
`2024-02-30` or a whole number of more than 4300 digits, however it is written, or lists nested more than 100 deep, or a
list that holds itself) keeps the values it had; either is written in the log and shown
on the overlay for 10 seconds, and LeafPeek goes on. A deleted file is written again. LeafPeek writes a file again when a setting is
changed from a display, so a player's own comments in it are not kept; a file that cannot be read is first kept beside it as
`<name>.broken-<time>.yaml`. A file that another program has open for a moment (on Windows: an editor that saves, a virus scanner) is
tried again for a second and never counts as damaged. If it stays open, a change from a display holds and is marked as not saved, and LeafPeek
writes it once the file is free, at the latest when LeafPeek stops (the same goes for a change that cannot be written for another reason; and
where the file and a display changed the same setting, the display's value is used, and LeafPeek says so; an edit that you
save while LeafPeek is trying to write is left in the file and taken in); at the start the plugin stays off until then; and when it is the core's file, `leafpeek run` ends and says
so, since it would not know which data folder to use. The values are kept as they were read, numbers included, and so are names that are not settings of
this version; only a number LeafPeek worked out itself, such as the text size after a click, is written with at most 12 significant
digits.

**Declaring.** Under `settings:` in `plugin.yaml`, each name has:

| Key | |
|---|---|
| `type` | `text`, `integer` (a whole number: `7`, not `7.0` or `true`), `number` (`2` counts as `2.0`) or `boolean` (`true` or `false`) |
| `default` | required, and must fit the type and limits |
| `description` | required: one line of at most 200 letters, shown above the setting in the file |
| `minimum`, `maximum` | optional, for `integer` and `number`; a `number`'s must be within about ±1.8 × 10^308, the range of a float |
| `local` | optional: `true` for a setting that only makes sense on the player's own computer. A host on a server leaves it out, so it is then missing from `plugin.settings`: read it with `plugin.settings.get(name, default)`, not `plugin.settings[name]`, which fails there. |

A name has lowercase letters, digits and `_`, starts with a letter, and has at most 40 letters. It cannot be a word YAML reads as
true, false or nothing (`y`, `n`, `yes`, `no`, `on`, `off`, `true`, `false`, `null`), nor `started`, nor `shown`, which was a setting of every plugin once. A declaration that
breaks a rule is left out, with a line in the log naming the plugin, the setting and the rule (a declaration holding, anywhere,
a whole number of more than 4300 digits, lists nested more than 100 deep or a list that holds itself is one); the plugin's other settings remain and
it starts. A `settings:` that is not a list of names (a list of words, or a line of text) leaves out all of the plugin's own settings,
with one line in the log, and the plugin still starts. (`restart: true`, "applies when LeafPeek next starts", is for the core's settings only.)

**One setting every plugin has**, first in its file: `started` (whether it starts with LeafPeek; at first the manifest's `on`, then
written whenever the player turns it on or off, but never by a crash). A plugin does not see it. Whether a plugin is drawn on the game is
no setting of the plugin: each display keeps that itself.

**Reading.** `plugin.settings` holds the plugin's own settings, read-only, from before `on_start` runs. `@plugin.on_settings` is called
with the new mapping after the player changed one; a plugin that reads `plugin.settings` where it uses a value does not need it.

**A plugin's folder may not be named `core`**: that name is the core's settings file, and such a plugin is not started (the log says
why).

## Groups of drawings

A player may want to hide some of what a plugin draws. That is a choice for one display, not a setting of the plugin, so the plugin only says
which of its drawings go together. It declares them in `plugin.yaml`:

```yaml
groups:
  recent_events: {description: "The last things noticed, such as level-ups."}
  details: {description: "The numbers behind each kill.", shown: false}
```

| Key | |
|---|---|
| the name | the rules of a setting's name. The overlay writes `recent_events` as "Recent events"; past 15 letters it is cut |
| `description` | required: one line of at most 120 letters |
| `shown` | optional: `false` for a group that is hidden until the player shows it |

A plugin has at most 8 groups. A declaration that breaks a rule is left out, with a line in the log, and the plugin still starts.

**Drawing in a group.** `When` puts shapes and parts in one:

```python
from leafpeek.plugin import Row, Text, When

@plugin.draw
def draw(state):
    yield Row("Kill Counter")                                   # always drawn
    yield When([Row("level_up 42")], recent_events=True)        # hidden with its group
    yield When([Text(10, 20, "12")], recent_events=False)       # drawn only while the group is hidden
```

- **Always draw everything.** The plugin is not told what a display hides, and another display may show it.
- With several groups in one `When`, all of it must hold: `When([label], deals=True, values=False)`.
- `When` is for shapes and for parts at the top of the panel, not for parts inside a section, and not for a web panel.
- `When` with a group that is not declared refuses the drawing.
- A display that keeps no choices, such as the web page, shows each group as it is declared.

**When labels share their room,** hiding one may move or change another. Then work out what is drawn for each combination, and give each label
the combinations it belongs to. The Market Analyzer does so for its four groups (`by_choice` in `rust/market/src/lib.rs`).

**The groups of the plugins that come with LeafPeek**, all shown at first:

| Plugin | Groups |
|---|---|
| Debugger | `inventory`, `shops` (NPC shops), `player_shops`, `descriptions` (the item description under the mouse), `gain_messages`, `read_areas` (every other area read, also those of a player's own readers), `recent_events` (the last things noticed). An item area that was not read, and a part that does not read, goes with its own group |
| Market Analyzer | `deals` (the percent, and what a hovered scrolled item would cost to make), `values` (the price read and the market values), `own_prices` (the last price you listed the item for), `checks` (`hover to check`, and what a hovered piece is) |

**From a setting to a group.** Plugins that declare `show_...` settings of their own go on working as before. Where a plugin turns a setting
`show_details` into a group `details`, the overlay takes over what the player had chosen in the plugin's settings file, once.

## Saying yourself what does not read

LeafPeek itself says which part of a panel does not read, on the web page's Overview and in one line on the overlay (docs/displays.md, "What is read now"). A plugin that says the same in its own words
marks the part of its panel in which it does, so that the player does not read it twice:

```python
from leafpeek.plugin import Explains, Row

@plugin.draw
def draw(state):
    for one in state.unread:
        if one.part == "stat":
            yield Explains(Row(f"{one.facts.get('stat', 'A stat')} does not read"), [one])
```

- **The list** has all that the part tells of: entries of `state.unread`, or a reader, a part and a code. LeafPeek says two things itself that are not in `state.unread`: `("player_shop", "seller", "unread")`,
  and `("minimap", "map", "unreadable")` or `("minimap", "map", "not_in_table")`.
- **An entry of `state.unread` is that one part.** A row marked for STR says nothing of DEX, though both have the code `value_unread`. A reader, a part and a code stand for all parts with that code.
- **Where LeafPeek's sentence does not say which part it is,** one marked part counts for all with its code. That is so for lines of the stats without a name, and for covered rows of a shop. Mark such a part only
  where you tell of all of them.
- **Mark only what the words really tell.** LeafPeek's line gives way as long as the part is drawn. Said twice is a small fault, and said by nobody a large one.
- **What nobody marks, LeafPeek says on the web page.** The overlay's line leaves out what is no fault or would stay for long: covered rows of a shop, the parts of the worn item, the word after Type, and the
  map's name. If the player should know of those on the overlay, your plugin must say it.
- LeafPeek's line gives way only where the player sees the part: the plugin runs, its card is open, the group that the part is in is shown, and the part is not among the lines behind "N more". So put it near the top. In a group it is `When([Explains(...)], checks=True)`.
- **Several parts in one sentence** of LeafPeek's: it gives way where the plugin tells of each of them, in one drawn part or in several.
- **The worn item** beside the hovered one: LeafPeek's sentence about it never gives way, whatever is marked.
- On the web page, the Overview's "What is read" says it, so the plugin's card there leaves marked parts out. The plugin's own page has them.
  A plugin that gives the card itself (`plugin.overview`) says there what follows from it, such as that nothing is recorded, and not what does not read.
- `Explains` is for parts at the top of the panel, not for shapes, not for a web panel and not for the card on the Overview. An older LeafPeek draws a marked part like any other.

## On a web page, and for other programs

A plugin does not know who shows it. Its panel also works on a web page without extra work (docs/displays.md). On
`leafpeek run`'s page, each plugin has a page of its own: its UI parts (its web panel where it has one, else its panel) laid out in a grid (stats as tiles, sections and
tables as cards), and its `row` parts in one card, in a font whose letters are all one width, so columns lined up with
spaces stay lined up. Run turns it on and off, and Settings changes its
settings, text included.

**Plugin pages are going** (the plugin-architecture item): `web/index.html` and
`host.page()` will be removed, and a plugin's panel will be described with UI parts that the web app and the overlay draw.
Write new plugins' panels with UI parts rather than a page of their own.

Two things are optional:

```python
@plugin.data                     # for programs and pages that want more than the panel
def data():
    return {"kills": len(kills)}
```

`report` beside `data` in the message `draw` is for LeafPeek's own plugins: what a developer's report keeps of them, such as why the Market Analyzer did not count a hover. Only fixed codes, numbers and yes or no are taken (docs/recordings.md, "Reports"), and another plugin's `report` is not asked for.

**What a page hands a plugin.** A web page that runs LeafPeek's reader (docs/displays.md) can hand a plugin something to show that it has from elsewhere, such as what other players hold:

```python
@plugin.on_handed
def handed(data):                # any value that JSON can hold, of at most 4,000 bytes
    shown["others"] = data if isinstance(data, dict) else {}
```

The plugin is drawn at once afterwards. **Believe nothing in it:** it comes from the page, and perhaps from strangers. Keep it in memory alone, and let no error quote it, since an error stands in your plugin's log; LeafPeek itself writes it nowhere. A plugin
that was off or has just started has nothing until the page hands it over again. Nothing hands over anything in `leafpeek run`.
**A plugin that a player loads from a file gets nothing from a page so far,** since other players' names can be in it (whether that changes is not decided). Its log says so once when the page had something for it. So draw something useful without it, and do not wait for it.

Party Quester takes `{"party": {"members": [{"name": "Ann", "you": true, "counts": [{"item": 4001024, "count": 12, "age": 3, "how": "read", "at_least": false}]}], "ends_in": 3600}, "note": null}`: at most 4 members, `age` and `ends_in` in whole seconds, `how` as `read` or `typed`. `note` is a sentence of the page's for the
card, or null. Without a party, `party` is null. The numbers grow old by themselves, and once `ends_in` has passed nothing of the party is shown.

`web/index.html` in the plugin's folder is shown on the plugin's page in a card, "Plugin's own page", below its UI parts. It gets `data`, `panel` and the rest with `postMessage`, and sends clicks back (docs/displays.md has the messages). A page can send clicks of its own, such as `search Opal`; `@plugin.on_click` gets the ids that are not buttons (a button always wins). The page runs without an address of its own, so its
scripts and styles belong in the file itself, and it cannot use `fetch`. `leafpeek run` shows the plugins on a web page at http://127.0.0.1:8770.

A plugin that crashes, or reads nothing for 10 seconds, is started again, and is turned off after 5 crashes in 10 minutes. It never stops the core or another plugin. For a plugin that runs shut in, in a web page, other rules count ([browser-reader.md](browser-reader.md#when-a-plugin-goes-wrong)); no page runs one yet.

A plugin's standard input and output carry its messages, so give every program a plugin starts its own:
`stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr`. A program given none of them takes the plugin's own, and on
Windows one given only some gets the plugin's own for the rest: what it prints then gets between the messages, which LeafPeek
refuses, and what it reads is taken from the plugin. With `sys.stderr`, what it writes goes to the plugin's log.

On a Mac, a plugin whose program is a script given by a path from its folder, such as `./start.sh`, sees its whole path as its own name (`$0` in a shell, `sys.argv[0]` in Python). That path can hold the player's name, so do not print it: what a plugin prints stands in its log.

When a plugin ends, however it ends (turned off, crashed, hung, too slow, LeafPeek shutting down, or LeafPeek failing to finish starting it), every program it started that is still in its process group (on Windows, its job object) is ended with it. They are ended at once, with no chance to save (on a Mac, with `SIGKILL`; on Windows, with `TerminateJobObject`), as soon as the plugin's own program has ended, often well before its 2 seconds are up. On Windows they also end if LeafPeek itself is ended. So a plugin that starts a helper program must wait for that program to finish before it ends. A program that puts itself in a session or process group of its own (on Windows, one started with `CREATE_BREAKAWAY_FROM_JOB`) is not ended; what it writes reaches the plugin's log only until the plugin has ended.

On a Mac, **no program of a plugin may ask at the terminal itself** (`/dev/tty`), as `ssh` does for a password. If LeafPeek was started in a terminal, macOS halts such a program without a word, and a plugin that waits for it waits too. Up to version 0.4.0 it was told at once that there is no terminal. Giving it `stdin=subprocess.DEVNULL` does not help, since it opens the terminal by itself. Tell it not to ask, as `ssh -o BatchMode=yes` does, or start it with `start_new_session=True`: it then has no terminal, but is not ended with the plugin either.

On Windows, start such a program with `CREATE_BREAKAWAY_FROM_JOB | CREATE_NO_WINDOW`, which gives it a hidden console of its own. With the breakaway flag alone it shares the plugin's hidden console, whose host process is in the plugin's job. If the plugin ends within about 20 milliseconds of starting it, as a plugin that crashes at once may, the program then ends too, before it runs at all (measured). Such a program, like any other, is given its three streams as said above.

Do not use `DETACHED_PROCESS` in place of `CREATE_NO_WINDOW`. The program then outlives the plugin too, but it has no console, so every console program it starts needs a new one. The Python of a virtual environment always starts one: the real Python. On Windows 11 the new console can come from Windows Terminal: on a busy computer such a program was seen to start more than 40 seconds late, and hidden consoles stayed behind.

```python
import os
import subprocess
import sys

if os.name == "nt":
    leave = {"creationflags": subprocess.CREATE_BREAKAWAY_FROM_JOB | subprocess.CREATE_NO_WINDOW}
else:
    leave = {"start_new_session": True}
subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=sys.stderr, stderr=sys.stderr, **leave)
```

## Logs

Everything a plugin writes on standard error, `print` included (the plugin library sends `print` there, so that it cannot get between
the messages), goes to its log: `logs/plugins/<name>.log` in the data folder, for example `~/LeafPeekData/logs/plugins/debugger.log`.
LeafPeek's core has its own, `logs/core.log`. On a server, each player's logs are in their own folder, `FOLDER/logs`
(docs/displays.md). Logs used to be `plugin-data/<name>/log.txt`; an old one is left as it was, and nothing new is written there.

- **Every line starts with its time**, local time with its offset from UTC: `2026-12-08 14:03:12.345 -0500 | what the plugin wrote`.
  Lines that LeafPeek itself writes into the plugin's log say so: `2026-12-08 14:03:12.345 -0500 LeafPeek: started (LeafPeek 0.1.0,
  protocol 1)`. LeafPeek writes `started`, `stopped (turned off by the player)`, `ended (shut down)`, `ended forcibly; it did not end
  within 2 seconds`, and when it crashes `crashed: <why>` (`stopped with exit code N`, `ended by signal N`, `read nothing for 10 seconds,
  so it was ended`, `was too slow for its events`, `could not start: …`, `failed: …`), then `starting it again in N seconds` or `turned off
  after 5 crashes in 10 minutes`. For a plugin that runs shut in, the reasons are also `hangs: it owed an answer for 10 seconds while its guard went on answering, so it was ended`, `is silent: neither it nor its guard answers, and a new guard does` and `was ended: …`. Then comes `starting it again at once`, `turned off after 3 ends in 10 minutes` or `it stays off until the player turns it on again`; and `stopped: other plugins ended while it ran, and it may have used too much memory`.
  The core's log says the same, naming the plugin and its log. LeafPeek's line about how a run ended
  is the last line of that run: nothing that run, or a program it started, writes afterwards is added (for a run turned off, nothing
  it writes later than 1 second after it ended).
- **A line is at most 2,000 letters**; the rest is cut, and the line ends with `… (cut)`. Bytes that are not UTF-8 become replacement
  marks. Plugins are started with `PYTHONUTF8=1`, so a Python plugin writes UTF-8 on Windows too. The home folder is written as `~`.
- **On a server, folders LeafPeek knows are written by name**, in your plugin's own lines too: `<folder>` for the player's, `<plugins>` for
  the operator's plugins, `<python>` for the program's (docs/displays.md, "What a player's logs hide"). The texts of your plugin's panel and web panel are treated
  the same way, an error in `draw` included; ids, shapes and `data` are not. This includes an `input`'s `value`: a player who sends it
  unchanged sends your plugin `<folder>/x`, and not the path, so do not put such a path there. Other paths you write stay, so leave
  them out: the player can read them. The times are in the player's time zone when the server gives it.
- **A log is kept to a size**: when it would grow past `log_file_kb` kilobytes (1024 unless the core's settings say otherwise), it becomes
  `<name>.log.1`, the older ones move up one, the oldest beyond `log_files_kept` (3) is deleted, and a new file is begun. A plugin that
  writes very much pushes its own older lines out, but cannot fill the disk, and never waits on its standard error: LeafPeek reads it
  even when the log cannot be written.
- **A repeated error is printed once.** The plugin library prints the traceback of an error in a handler or in `draw` once; the same
  traceback again only adds to a count, printed as `the same error again, N times` at most once a minute, before a different error, and
  when the plugin ends.
- **An event's old name is pointed out.** `plugin.on("session_started")` or `plugin.on("session_ended")` writes
  `plugin.on asks for session_started, which is now called stint_started` (or `session_ended` ... `stint_ended`); such a
  function is never called, since LeafPeek sends only the new names. A `plugin.yaml` naming one gets the same warning in
  the core's log.

**What a log may keep.** LeafPeek's own log and the logs of the plugins that come with it follow this rule, and every plugin should:

- **Never** other players' names, sellers' names, shop titles, chat, or any other text another person wrote in the game; never
  pictures; never the whole state or all values at once.
- **May** keep item names and ids and map names (fixed game data); reader and area names and their reason codes; numbers such as
  sizes, scales and times; plugin names; file names in the data folder. **The player's own character name may appear**: this is
  allowed on purpose.
- **Error messages are the one exception.** A traceback keeps its error's message, since that is often the only clue to a fault, and a
  message may, rarely, quote the value it failed on. The bundled plugins write nothing to their logs but such tracebacks. LeafPeek never
  sends a log anywhere; it stays on the computer (or in the player's folder on a server).

The core does the same: when a plugin draws something that cannot be drawn, its problem line and the core's log name the place and
the kind of value (`panel 2, notice: text is a list, not text`), never the value itself. LeafPeek cannot check what another author's plugin writes; it can only ask.

## In another language

One JSON object per line. The plugin reads them on standard input and answers on standard output. Standard error goes to its log, a line
at a time with the time before each (see "Logs" above); write it as UTF-8.

| From the host | Holds |
|---|---|
| `hello` | `protocol` (1), `leafpeek` (LeafPeek's version, such as `"0.2.0"`), `data_folder`, `settings` (its own settings, as `plugin.settings` holds them), `development` (`true` in LeafPeek's development mode, in which it takes a plugin's `report`; missing otherwise) |
| `settings` | `settings`: all its own settings, after the player changed one |
| `event` | `event`: `kind`, `stint`, `time`, `sequence`, `data`. A **stint** is one continuous stretch of one character in one game window, started and ended by the core (`stint_started`, `stint_ended`); it is not the Progression Tracker's session, which the player starts and ends |
| `state` | `time`, `values`, `areas`, `scale`, `text_size`, `picture_time`, `new_picture_time`, `unread` (a list of `reader`, `part`, `code`, `facts`, `place`; see "Parts that do not read") |
| `click` | `id` of a button, a value's button, a table row or a chip |
| `input` | `id` of an `input` part, and `text`: what the player typed (at most 200 letters) |
| `page` | `id` of a paged table, and `offset`: the row the player asked to start from |
| `handed` | `data`: what a page hands the plugin to show ("What a page hands a plugin", above). Only in a host that runs in a web page |
| `refused` | `why`: the words for why its last drawing was refused, once for the same words. Only for a plugin that runs shut in; the kit writes them into the browser's console |
| `goodbye` | nothing; save and end within 2 seconds |

Any shape, and any part at the top of `panel`, may have `when`: the groups that must be shown (`true`) or hidden (`false`) for it to be drawn, such as
`"when": {"recent_events": true}` ("Groups of drawings", above).

A drawing may have `explains`: which parts of `panel` tell the player what does not read ("Saying yourself what does not read", above). `at` is the part's number, from 0, and `of` has the reader, the part
and the code of each thing that it tells of: `"explains": [{"at": 2, "of": [["descriptions", "stat", "value_unread"]]}]`. That stands for all parts with this code. For one part alone a fourth entry has its
facts: `["descriptions", "stat", "value_unread", {"box": 1, "stat": "STR"}]`. The facts that count are `box`, `stat` and `need` of `descriptions`, and `row` of `player_shop`.

A plugin must ignore a message of a type it does not know, since a later host may send more. The only answer is `draw`, which replaces the one before.
The host ignores a `collect` message (a collection task's capture or recording, or a `report` of something LeafPeek failed to read) from any plugin but LeafPeek's own Development plugin (docs/recordings.md, "Collection tasks" and "Reports"), and says so once in the core's log. `data` is optional, and can be any JSON value:

```json
{"type": "draw",
 "shapes": [{"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "good"},
            {"shape": "label", "x": 5, "y": 6, "text": "−8%", "tone": "good", "mark": "down", "style": "chip", "anchor": "top-right"}],
 "panel": [{"type": "stat", "label": "Kills", "value": {"number": 12, "note": "340 EXP from the last ones"}, "tone": "good"},
           {"type": "row", "pieces": [{"button": "Reset", "id": "reset"}], "tone": "bad"},
           {"type": "table", "columns": ["Kill", "EXP"], "rows": [{"cells": [{"number": 12}, {"number": 40}]}],
            "id": "latest", "total": 12, "offset": 0}],
 "data": {"kills": 12}}
```

`panel` holds the parts and `shapes` the shapes of "UI parts" above. The forms from before UI parts are still taken: a row
without a `type` (`{"colour": "#ffe060", "parts": [{"text": "12 kills"}, {"button": "Reset", "id": "reset"}]}`), and the
shapes `box` and `text` (`{"shape": "text", "x": 5, "y": 6, "text": "+8%", "colour": "#d00000", "size": 12, "right": false,
"background": "#ffffff"}`). LeafPeek turns them into a `row`, an `outline` and a `label`.

`web_panel` is optional: a list of parts like `panel`, which web pages draw in place of it ("Parts for web pages alone" above). Leave it out,
or send `null`, for none; an empty list is a page with nothing on it. Its places are named `web panel 2` in a refusal.

`overview` is optional in the same way: a list of parts, which the web page's Overview draws on the plugin's card ("The plugin's card on the Overview" above). Leave it out, or send
`null`, for a card made from the panel. No part in it has a `when`. The host does not look whether an id does the same as elsewhere in the drawing: a click comes with the id alone. Its places are named `overview 2` in a refusal.

`report` is optional, and taken in development mode from LeafPeek's own plugins alone. No page and no program gets it. It can be any JSON value, up to the size of `data`, and `null` says that there is none.

**The host checks the newest drawing**, and refuses one it cannot use whole: a part, shape, tone, mark or field it does not know, a
value of the wrong kind, a number out of range, a drawing beyond a limit, a line too long to be a message (1 MB), or a line
that is not JSON. The plugin's last good drawing stays, and its problem line, on the overlay and the web page, says why by
place, never quoting what the plugin sent: `Kill Counter's drawing was refused: panel 2, table, row 14, cell 3: a price below
0 (LeafPeek 0.2.0)`, or `… refused: the drawing was too long (…)`, or `… refused: the drawing was not readable (…)`. Places
are counted from 1 (`panel 2` is the second entry). The reason stays until a drawing is accepted or the plugin is started
again; the core's log says it once each time a plugin goes from an accepted drawing to a refused one. A plugin newer than the
LeafPeek running it can read `hello`'s `leafpeek` and leave out what that version does not know. The host reads what a plugin
writes as soon as it arrives, and checks at most two of its drawings each time it steps (several times a second). A drawing
that a newer one replaced before it was checked is dropped unchecked: it is never shown and never refused, so the last good
drawing is the last good one that was checked. A line that is too long or not readable is still refused at once, and does
not drop a drawing waiting to be checked. That refusal is cleared soon after if the drawing sent before the line is then
checked and accepted, so a plugin that sends a good drawing and then a garbled line may show the good drawing and no problem.
