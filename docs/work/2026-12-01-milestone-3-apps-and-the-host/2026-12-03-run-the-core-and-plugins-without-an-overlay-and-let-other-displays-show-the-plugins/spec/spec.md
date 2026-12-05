# Spec: the core and plugins without an overlay

## Capability changes

- `frames/push` (changed: exists). `apps/embed`, `apps/overlay`, `apps/connect` (changed: gaps).
- `apps/displays` (new): a developer can show the plugins on a display of their own, such as a web page.

## Problem

`leafpeek run` is the only way to run plugins. It needs a Mac with the game on it, always shows an overlay, uses one fixed data folder, and saves recordings by itself. A plugin can only be shown by that overlay.

## Goals

1. A Python program can run the core and the plugins for one player with no overlay, no game and no Mac, from pictures it hands over.
2. Any number of displays, none included, can show the plugins and send back clicks. The overlay is one of them, and can be on another computer.
3. Every plugin can be shown on a web page without extra work, and may bring an HTML page of its own.
4. Local play with `leafpeek run` stays as it is.

## Non-goals

- A web application, accounts, consent, or many players. A server developer makes one `Host` for each player.
- Network connections, tokens and encryption. All messages are JSON, so a server carries them over its own connection. LeafPeek's own connection stays in milestone 4.

## Design

**Pictures.** `PushInput()` is a frame input. `submit(picture)` takes a PNG as bytes, or an array. JPEG is refused, since it blurs the letters. A picture gets the time at which it arrives, on the same clock the plugins see. At most 8
wait, and the oldest are dropped. After 3 seconds without one, the engine is told `stream_lost`.

**`Host(frames, folder, plugins=())`** runs the engine and the plugins on threads of its own, with everything it writes in `folder`. `plugins` are folders that hold more plugins, which several hosts may share. It has:

| | |
|---|---|
| `start()`, `stop()` | |
| `view()` | what every display shows now, as plain JSON data |
| `send(message)` | a message from a display: `click` (plugin, id of a button), `turn` (plugin, on or off), `text_size` (size) |
| `page(plugin)` | the HTML file that shows a plugin |
| `engine` | for programs that want the values and events themselves |

Both can be called from any thread. `send` only puts the message in a queue, and refuses unknown ones.

**The view** has the picture's size, the interface's scale, the status bar's place, a notice, and for each plugin: name, title, whether it is on, its problem, its `shapes` and `panel` as it sent them, and its `data`.

**Plugins** may add `data` to a `draw` message: any JSON value for programs and pages to use. What a browser could not read (`NaN`), and more than 200,000 letters, are refused. In the kit: `@plugin.data`.

**Web pages.** `leafpeek/host/web/panel.html` shows any plugin's panel, with working buttons. A plugin with a `web/index.html` is shown with that instead. The server's page puts the file in an iframe (a page inside a page) with
`sandbox="allow-scripts"`, which keeps it away from the server's cookies, and they exchange three messages with the browser's `postMessage`:

| | |
|---|---|
| `{"type": "ready"}` | from the plugin's page, when it can receive; the server's page answers with the latest view |
| `{"type": "view", "plugin": …}` | to the plugin's page: its part of the view |
| `{"type": "click", "id": …}` | from the plugin's page |

The server's page tells which plugin a message is from by `event.source`, since a sandboxed page has no address of its own. For the same reason a plugin's page cannot use `fetch` or module scripts for its own files.

**The overlay** becomes a display: it gets views, sends messages, and keeps its own layout, text size and hiding. `leafpeek run` connects one inside the same program. `leafpeek overlay` is the same overlay as a program of its own,
which reads views on standard input and writes messages on standard output, one JSON object per line like a plugin. Shapes are placed in the pixels of the view's picture, and the overlay scales them to its own window.

**What records by itself** (clips of level-ups and deaths, debug pictures, items to look up) leaves the host. Only `leafpeek run` adds it.

## Acceptance criteria

1. A test runs a `Host` with pushed pictures and no overlay, reads the tracker's panel and data from `view()`, and starts a session with `send()`.
2. Two hosts in one process, with different folders, do not share sessions or files. Nothing is written outside the folder.
3. A click on an overlay that is connected only by lines of JSON reaches the plugin (with a fake game window).
4. `panel.html` shows the tracker's panel in a browser, and its buttons work. A plugin's own page replaces it.
5. `leafpeek run` behaves as before, and its tests pass.

## Risks

- Pictures from a browser may be too blurred to read. A test with the real game comes first; its result goes into design 5.5.
- A view is sent about 10 times a second. Most of it does not change, so a server may send only changed ones.
- The text size belongs to a display, but plugins that place text on the game need it. With several displays, the last one that set it wins.

## Changes after the spec review (2026-12-03)

Accepted and answered above: the folder is made absolute, shared plugin folders, checks on `data`, `turn` instead of `toggle`, the page's messages, and where the picture's size comes from (the engine). The review also found that the progression
tracker never heard that the game was minimised; that is fixed in the plugins' own work item. Not accepted: leaving out a plugin's own page, since the request asks that plugins can show themselves with HTML and JavaScript.
Left for the test with a browser: whether its pictures include the window's title bar, which would move what the overlay draws.
