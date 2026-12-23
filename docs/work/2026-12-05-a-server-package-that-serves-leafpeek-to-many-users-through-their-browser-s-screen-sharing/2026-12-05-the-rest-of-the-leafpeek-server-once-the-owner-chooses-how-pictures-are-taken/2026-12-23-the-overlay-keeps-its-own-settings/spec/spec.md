# Spec: the overlay keeps its own settings

## Capability changes

- **Changed: `tools/settings-window`, `tools/overlay`.** What the overlay shows, and how large, is chosen in the overlay's window and kept in `overlay.json`.
- **Changed: `host/settings`, `host/manage-apps`, `tools/plugins-web-page`.** The core and the plugins no longer have these settings, and the web page no longer
  lists them.
- **Changed: `plugins/market-analyzer`, `plugins/progression-tracker`.** Hiding is no setting of theirs any more.
- **Changed: `apps/displays`.** The view names each plugin's groups of drawings, and a display hides them by itself.
- **New term: `drawing-group`.** Changed terms: `setting`, `settings-window`.

## Problem

- **The overlay changes other people's settings.** Its Hide button writes `shown` in the plugin's file, and its text size `text_size` in the core's (`Screen._set`
  and `_plugin_setting`, `leafpeek/host/screen.py:221` and `:351`). The web page shows and changes the same values.
- **A plugin works out other things when a drawing is hidden.** With `show_deals` off, the Market Analyzer does not judge a hovered item
  (`leafpeek/plugins/market_analyzer/main.py:480`), so its web page loses that sentence. With `show_recent_events` off, the Debugger's list goes from the web page too.
- **The overlay has no switches for the `show_...` settings.** A player opens the plugin's file for them.

## Goals

- One file, `overlay.json`, holds everything the player chose about the overlay, and only the overlay reads and writes it.
- A choice in it changes no file of the core or a plugin, nothing on the web page, and nothing a plugin works out.
- What the player sees on the game stays as it is today, for every combination of switches.
- The earlier choices are kept.

## Non-goals

- The connection of the overlay with a page in the browser, and settings kept with an account.
- `font_set`, which says how the game is read, and the item icons' setting, which says whether anything is downloaded.
- Settings of the core or a plugin changed on the overlay beyond what its window has today (Start and Stop).
- A page of its own that a plugin hides parts of. Groups are for a display's choice alone.

## Design

### Groups of drawings

A plugin declares in `plugin.yaml` what a display can hide:

```yaml
groups:
  recent_events: {description: "The last things LeafPeek noticed, such as level-ups.", shown: true}
```

- The name follows the rules of a setting's name. A display writes `recent_events` as "Recent events".
- `description` is one line of at most 120 letters. `shown` says whether it is shown at first; without it, it is.
- At most 8 groups, which is what the settings window has room for.
- A wrong declaration is left out and reported, as a wrong setting is.

In its drawing, a plugin puts things in a group with `When`:

```python
yield When(noticed(...), recent_events=True)       # hidden with its group
yield When([label], deals=True, values=False)      # drawn only while "deals" is shown and "values" is not
```

On the wire each shape, and each part at the top of the panel, may have `when`: `{"deals": true, "values": false}`. All of it must hold. The plugin always sends
everything, and never learns what a display hides. A `when` that names a group the plugin did not declare refuses the drawing, as any unknown field does.

The view gives each plugin's `groups`, in the order declared. **A display that keeps no choices**, such as the web page, shows each group as declared.

### The Market Analyzer

One group for each label is not enough. The labels beside a row share one line or two: where one stands, and which words it takes, depends on which others are there
(`_beside_row`), and the `-` comes only where no other label says more. So the second form of `When` is needed.

- The plugin works out the labels for each of the 16 combinations of its four groups, for the text size it is told, by the same function as today.
- A label that is the same in several combinations is sent once for them, or with as few conditions as they need.
- Combinations that cannot differ for a row are not worked out again: most rows have no mark and no price of the player's own.
- The panel's line that counts the good deals is chosen the same way. The hint for a hover belongs to `checks`, the verdict on a hovered item to `deals`.
- The verdict is now always worked out, so the web page has its sentence whatever the overlay hides.

A shop shows 6 rows, so the number of drawings stays far below the limits. The time and the size of a drawing are measured, and criterion 5 limits them.

### The Debugger's list of recent events

`recent_events` is a group. The overlay can hide the list; the web page always shows it, since the page is not the overlay.

### The text size: what the code does not allow

A plugin places its labels by the text size: whether two lines fit beside a row, and how far above its box a label stands (`State.text_size`; `boxes` in the Debugger,
`_beside_row` in the Market Analyzer). The overlay cannot do that afterwards, and there are too many sizes to work out each. So here the plugin must be told.

- **The choice belongs to the overlay:** it is kept in `overlay.json` alone.
- **The overlay says it to the host while it runs,** with the message `text_size`, which exists. The host now only remembers it, writes it nowhere, and passes it to the
  plugins as `State.text_size`, as today. Nothing said means 1.
- The view has `text_size`, the size the host was told, or `null`. An overlay says its size at its first view, when the player changes it, and when the view says
  `null`, as after a restart of the host; this last at most once a second.
- It changes nothing on the web page, which draws no labels on the game.
- **Its limit:** with two overlays on one host at the same time, the labels that plugins place on the game follow the size said last. Each overlay's cards, dock and window
  keep their own.
- **An overlay that goes says so,** with the size `null`. The host then forgets the size, and an overlay that stays says its own. Two that stay never answer each other. One that is
  stopped by force says nothing, so its size stays until another is said.

### What else is the overlay's

- **`shown` becomes the overlay's,** for every plugin. No plugin may declare a setting of that name, as today.
- **`capture_delay` becomes the overlay's.** Only the overlay's Capture button waits for it, and nothing in the core reads it.

### `overlay.json`

```json
{"places": {}, "folded": [], "settings": {"text_size": 1.15, "capture_delay": 0, "shown": {"debugger": false}, "groups": {"debugger": {"recent_events": false}}}}
```

- A wrong value in `settings` costs only itself, with a line in the log. A damaged file is set aside, and one that cannot be opened is left alone, as today.
- It is written through a temporary file beside it that then replaces it, with a name of its own for each overlay. Of two overlays on one folder, the last to save wins.
- A file that cannot be written is tried again each second. The overlay says so on the game once for each run of failures.
- Choices for plugins that are not there now are kept, and so are names in `settings` that this version does not know.

### Earlier choices

The settings files keep names that are no setting any more, under "Not a setting of this version; kept as it was" (`render`, `leafpeek/host/settings.py`). So the old values
stay readable, and an older LeafPeek still finds them.

- **The host offers them in the view,** as `earlier`: `{"core": {"text_size": 1.2}, "debugger": {"shown": false, "show_shops": false}}`. It offers only `text_size` and `capture_delay`
  of the core, and each plugin's `shown` and `show_<group>` for a group that it declares.
- **The overlay takes each over that it has no choice of its own for,** before its first drawing, and writes `overlay.json`. From then on its own counts.
- So it is the same for `leafpeek run --overlay` and for `leafpeek overlay`, whose host is on another computer. The overlay reads no file of the core.
- The text size and the delay that an older `overlay.json` holds count only where the host offers none. The core no longer reads that file.
- Someone who deletes `overlay.json` gets the earlier choices again, as long as they are in the settings files.

### The settings window

- For the chosen plugin: Configure, Start or Stop, Open logs and Report issue, which are the plugin's.
- Below it, under **"On this overlay"**: Show on game, and a switch for each group. Text size, the Capture delay and Hide all drawings are there too.
- Under **"LeafPeek"**: the core's Configure, Open logs, Report issue, and what else is there today.
- After a switch is pressed, the group's description stands where a plugin's problem stands, if it has none.
- The window keeps one height, with room for 8 switches in two columns.

### The web page

"Show on game" goes from a plugin's page and from Settings. The other settings go by themselves, since the page lists what the host declares. The library's reader leaves out
what a group's declaration hides.

### Plugins made by others

A plugin that declares `show_...` settings has them as before: in its file, on the web page, and told to the plugin. One that turns such a setting into a group of the
same name gets the player's earlier choice taken over in the same way.

### Older and newer LeafPeek together

- A new overlay with an older host: it takes over `text_size`, `capture_delay` and `shown` from the older view once, and hides by its own from then on.
- **An older overlay with a new host draws wrongly.** It ignores `when`, a key it does not know, so it draws the Market Analyzer's alternatives on top of each other,
  and shows every group. It draws at the usual size, and its Hide and text size are refused.
- This is not worked around, and the view has no second field for it: LeafPeek is not released, and every display in the repository is changed together.
  `docs/displays.md` names the keys that a display must know, `when` among them.

## Acceptance criteria

1. **No file but its own.** With a running host and its overlay's `Screen`: changing Show on game, a group, the text size and the delay leaves the bytes of `core.yaml` and of every plugin's
   file as they were, and `overlay.json` holds the four.
2. **The same view.** The same changes leave the view's `plugins` as they were, apart from places and sizes of shapes after a change of the text size.
3. **The same labels.** For each of the 16 combinations, at text sizes 0.6, 1, 1.4 and 2.5, for another player's shop and the player's own, the labels and panel rows left after hiding equal
   those that the code before this change gave with the same settings. The expected ones are written by that older code into a file of the tests.
4. **The Debugger.** For each of its 7 groups, hiding it leaves what the older code drew with that setting off. The view for the web page still has the recent events.
5. **Cost.** The Market Analyzer's drawing of 6 rows, all kinds of label among them, takes at most 20 ms on the Mac and is at most 60 KB as JSON; the measured numbers are in the
   implement round.
6. **Taken over once.** Files as an older LeafPeek wrote them, with `shown: false`, `show_shops: false`, `text_size: 1.3`, `capture_delay: 5`: after the first drawing the overlay has all four, for
   both programs. After a change on the overlay and a new start, its own counts. The settings files' bytes are unchanged.
7. **Damaged files.** An `overlay.json` that is not JSON is kept beside the new one, and wrong values in `settings` cost only themselves.
8. **Other plugins.** A test plugin with a declared `show_rows` setting gets it in `plugin.settings`, can change it from a display, and has it in the view's `declarations`.
9. **The page.** `declarations` holds no `text_size`, `capture_delay`, `shown`, or `show_...` of the plugins that come with LeafPeek. The page has no "Show on game".
10. **The text size.** After the overlay's first view, a plugin's `State.text_size` is the overlay's. After a new host, it is again, without the player doing anything.

## Risks

- **Labels that differ from today's** in a combination nobody tests by hand. Criterion 3 compares all of them with the older code.
- **More work for each drawing** of the Market Analyzer. Measured (criterion 5).
- **The window is higher** by about 100 interface pixels. At 800 x 600, the game's smallest window, it still fits below the dock; a test checks it.
- **A conflict with `picture-rate`,** which adds a setting in the same files. The changes there are kept small.

## QA plan

Needs the Mac with the game, and `leafpeek run --overlay`. Before the first start, note which plugins are hidden, and the text size.

1. **Start the new version.** What was hidden before is still hidden, and the text is as large as before.
2. **Open Settings on the game and choose the Debugger.** Below "On this overlay" are Show on game and seven switches. Turn off Recent events: the list goes from the game, and is still on
   the Debugger's web page.
3. **Hide the Progression Tracker with Show on game.** Its card goes; its web page goes on counting.
4. **Open another player's shop.** Turn the Market Analyzer's four switches off and on in turn. The remaining labels move together as they did before.
5. **Change the text size.** Cards and labels follow. The web page stays as it is.
6. **Look at Settings on the web page.** Neither the text size, nor the Capture delay, nor any "Show ..." is there. The good and bad deal percent are.
7. **Stop and start again.** Everything on the overlay is as you left it.

Not tested by hand: two overlays at once, damaged files, and a host on another computer.
