# Spec: the view's additions for the web app

Child 2 of "The web app and its UI parts, served on the player's computer". Written 2026-12-16 at the spec stage.

The parent's spec (`../spec/spec.md`, revised after review round 1 and accepted on 2026-12-16T20:10Z) is the contract. This
child takes its criteria 4 and 8 to 10, and 34 for what it adds, and the sections "What the view gains", "Text settings that
take only some values" and "Serving it" (`/send`'s reason only). The parent's plan, "Step 2" and Decisions 6 and 7, says
what it delivers and which files it touches. Nothing the parent settled is reopened here; this spec only makes it exact.

Claims not checked in the code are marked **(assumption)**. Code was read on `main` at commit `b46be869`, after the
run-by-default item (this child's blocker) merged.

Edited at the implement stage (2026-12-16), as the orchestrator's comments on the spec and the plan asked: brief
capture failures are handled here ("When it changes", criteria 4, 20 and 21); the non-goal and the risk that said otherwise
are gone.

## Capability changes

| Capability | Change |
|---|---|
| `apps/displays` (Show plugins on my own display) | changed: the view also says how reading goes (`reading`), which settings exist and what each takes (`declarations`, with `choices` on the core's `font_set`), each plugin's setting values (`settings`) and whether it has a page of its own (`own_page`). The local page's `/send` says why it refused a message. |

No other capability changes here. `tools/plugins-web-page` and `host/settings` are the parent's, changed by child 3, which
draws from these keys. The page players see does not change in this child.

No taxonomy term is added. The view's key `reading` means "how reading goes", which is not the taxonomy's term **reading**
("one result from a reader"); see "Risks".

## Problem

What the code does today, for what this child fixes:

1. **"No game window" looks like "reading".** The view's `picture` is the size of the last picture, set when a picture is
   read (`leafpeek/engine/loop.py:186-187`) and never cleared. An observation without a picture changes nothing a display can
   see (`loop.py:171-174`), and its reason (`leafpeek/platform/base.py:72-81`) does not reach the view
   (`leafpeek/host/host.py:211-223`). The view does not say how many pictures a second are read either.
2. **A display cannot build a settings form.** The view carries the core's values (`host.py:221`) and each plugin's `started`
   and `shown` (`host.py:222-223`), but not a plugin's other values, and not which settings exist, their kinds, limits or
   descriptions. Those live only in the host's `File` objects (`host.py:126-138`, `leafpeek/host/settings.py` `Setting`).
3. **`font_set` looks like free text.** It is declared `type: text` (`leafpeek/host/settings.yaml:25-31`), but only `auto`,
   `crossover` and `windows` are used (`leafpeek/engine/glyphs.py:35` `CHOICES`; `host.py:51-55`). Nothing in the view says so.
4. **A display cannot tell which plugins have a page of their own.** Only `Host.page()` knows (`host.py:264-267`); today the
   Market Analyzer alone has one (`leafpeek/plugins/market_analyzer/web/index.html`).
5. **A refused message is silent.** `do_POST` answers 400 with an empty body for any `ValueError` or `TypeError`
   (`leafpeek/host/web_page.py:107-111`), so the page cannot say why. The host already has the reason: `Host.send` raises
   `ValueError` with it (`host.py:233-262`).
6. **A `Content-Length` below 0 holds the request open.** `min(int(...), 10_000)` (`web_page.py:108`) passes a negative
   number to `rfile.read`, which then reads until the browser closes the connection. Found while reading the line this child
   rewrites.
7. **`data_folder`'s description gives YAML-only advice.** "On Windows write it with / or in single quotes, not in double
   quotes." (`settings.yaml:11`) means nothing in a text field on a page.

## Goals

1. The engine says how reading goes, on the pictures' own clock, and the view passes it on as `reading`.
2. The view holds every setting's declaration, for the core and each plugin, so that a display can build a form with no other
   request; and the values of all of a plugin's settings.
3. The view says which plugins have a page of their own.
4. The local page's `/send` answers a refusal with the host's reason as plain text.
5. `data_folder`'s description is true both in the file and on a page.
6. `docs/displays.md` and README describe the additions.

## Non-goals

These are close enough to drift in, so they are named:

- **Drawing any of this on the page.** Child 3 builds the app that reads these keys. `PAGE` in `web_page.py` does not change.
- **Clearing `picture`.** The overlay keeps using the last picture's size (`leafpeek/tools/overlay.py:35`,
  `leafpeek/host/screen.py:364`). `reading` is added beside it.
- **`choices` in a plugin's declarations, or a label field.** Both would change the plugin protocol (parent's non-goals).
- **A label for each setting.** Child 3 makes labels from names.
- **`host-process`.** Its `V` message carries the same view, so it gains the keys with no change of its own. Its `M` message
  already answers a refusal with `E` and the reason (`leafpeek/host/process.py:168-172`).
- **The overlay and its settings window.** They read the view leniently and ignore new keys; nothing there changes.

## Design

### The engine: `state.reading`

`StateView` (`loop.py:53-66`) gains `reading`, a small frozen record with three fields. The record replaces the whole value
at once, so a reader on another thread always sees a consistent one.

| Field | Python | In the view |
|---|---|---|
| `state` | `"waiting"`, `"reading"` or `"no_picture"` | the same text |
| `reason` | a `CaptureReason`, or `None` | its `.value` (`"window_gone"` …), or `null` |
| `per_second` | an `int`, or `None` | a whole number, or `null` |

The record's class is not called `Reading`: `leafpeek.extend.Reading` already has that name and `loop.py` imports it
(`loop.py:24`). Its name is the plan's choice.

**When it changes.** `Engine.process` sets it after handling an observation, at the same point it sets the values, the areas
and `picture` (`loop.py:185-187`). An observation whose handling raises leaves `reading` as it was, as it leaves the view's values, areas and `picture`.

- Before any observation: `waiting`, `None`, `None`.
- After an observation with a picture: `reading`, `None`, and `per_second` as below.
- After a **brief failure** (an observation without a picture whose reason is `timed_out` or `failed`) before the engine's
  own notice is due: `reading` is left exactly as it was. The run of pictures goes on and `per_second` keeps its value; a
  state of `waiting` stays `waiting`.
- After a brief failure once the notice is due: `no_picture`, its reason, `None`. The run ends.
- After any other observation without a picture (`window_gone`, `minimized`, `off_screen`, `permission_missing`,
  `stream_lost`, or no reason at all): `no_picture`, that observation's `reason`, `None`, at once. The run ends. Every input
  the host uses gives a reason with no picture (`leafpeek/engine/inputs.py:106`, `:110`, `:153`, `:204`), so `reason` is
  `None` here only for an input that breaks that rule.

**Brief failures and the engine's notice.** The engine says "No pictures of the game are arriving…" (`_explain` in
`loop.py`) once brief failures have gone on for `FAILING` (3 seconds), counted from the first brief failure since the last
picture or the last observation of another kind. `reading` uses the same two reasons (one named set, `BRIEF`, in `loop.py`),
the same clock (`_failing`) and the same constant, so the observation that makes the notice is the one that turns `reading`
to `no_picture`, and a page never shows "no picture" for a single slow capture.

**`per_second`**, on the frame input's clock (each observation's `time`, never the computer's clock):

- A **run** of pictures starts with the first picture after the start or after an observation that ended the previous run.
  An observation without a picture ends the run, except a brief failure before the notice is due (above).
- At each picture, at time `t`: `count` is the number of pictures of this run whose time is above `t − 5` and at most `t`
  (this one included). `per_second` is `(count + 2) // 5`, the count over 5 seconds rounded to the nearest whole number.
- It is `None` while `t − (the run's first picture's time)` is below 5.

So it changes only when a picture is handled, and at a steady rate it keeps the same value from picture to picture: a view
taken between two pictures, or at a steady rate, is the same text. Times from every input rise: they come
from the monotonic clock (`inputs.py:61-64`, `:86-87`, `:172-173`) or a recording's own times (`:156-158`), and `PushInput`
drops a picture that arrives after a newer one (`:185-186`). **(Assumption:** a recording's times rise; not checked here.**)**

README's "Using LeafPeek from Python" names `engine.state.reading` (the [Public-Engine-API] entry fires: `engine.state` is
public).

### The view

`Host.view()` (`host.py:211-223`) gains four keys. Every key it has today keeps its meaning and value.

**`reading`**: `{"state", "reason", "per_second"}`, from `self.engine.state.reading`, read once per view.

**`declarations`**: an object with one entry for `"core"` and one for each plugin, in the order of `plugins` (no plugin may be
named `core`: `leafpeek/host/plugins.py:35`, `:125`). Each entry is a list of that owner's settings in the order its file
lists them (`File.settings`), and each setting is:

```json
{"name": "capture_delay", "type": "integer", "default": 0, "description": "Seconds the overlay's Capture button waits, …",
 "minimum": 0, "maximum": 30, "restart": false}
```

- Exactly these seven keys. `minimum` and `maximum` are `null` when the declaration has none. `local` is not sent: a
  host shows only what it has.
- **The list holds exactly the settings `send` takes a `setting` for.** A `local` setting is there only on a host made with
  `local=True` (`host.py:128`), as `send` refuses it otherwise (`host.py:258-260`).
- **A plugin's list begins with `started` and `shown`**, which the core gives every plugin (`settings.py:310-313`, `for_plugin`), with
  their own descriptions. They are settings `send` takes; child 3 draws them as the Run and Show on game switches, not again
  in the form.
- **`choices`**: the core's `font_set` alone has an eighth key, `"choices": ["auto", "crossover", "windows"]`, made from
  `glyphs.CHOICES` when the view is built, so it cannot drift. No other setting, and no plugin's, has `choices`.
- **`send` keeps `font_set` to its `choices`**: a `setting` message for the core's `font_set` with any other value is refused
  with "core's font_set must be auto, crossover or windows, not 'bogus'" (added in implement round 2, from review round 1:
  `type: text` alone let any text through, which the engine then could not use).
- `settings.py` gains one function that gives a `Setting`'s declaration as this JSON, so `host.py` does not build it by hand
  (parent's plan, Step 2).
- The declarations do not change while the host runs, so they never make two views differ.

**A plugin's `settings`**: all its current values, `started` and `shown` included, as `dict(self._values[name])`. `started`
and `shown` stay as keys of their own too, for displays that read them today.

**A plugin's `own_page`**: `true` when `Host.page(name)` is not `panel.html` (that is, the plugin has its own
`web/index.html`), otherwise `false`. Today it is `true` for `market_analyzer` alone among the built-in plugins.

### `/send`'s answer

`do_POST` in `web_page.py` changes; the rest of the file does not. Its checks of `Host` and `Origin` (`web_page.py:104-106`)
stay first.

| The request | Answer |
|---|---|
| a message the host takes | 204, as today |
| a message the host refuses (`Host.send` raises `ValueError`) | 400, `text/plain; charset=utf-8`, the body is the error's text, exactly |
| no `Content-Length`, one that is not a whole number, one below 0, or one above 10,000 | 400, "Not a message LeafPeek understands.", with the body not read |
| a body that is not JSON (or not UTF-8) | 400, "Not a message LeafPeek understands." |

- Reading the body and calling the host are two separate steps, so a decoding error is never reported as the host's reason,
  and the host's reason is never replaced by the general sentence.
- A `Content-Length` above 10,000 is refused without reading anything, like the lengths above (changed in implement round 2,
  from review round 1: reading only the first 10,000 bytes, as before, carried out a message padded past the limit). A length
  written with more digits than 10,000 has (five) is refused the same way whatever its value, so that no length is too long
  to compare (implement round 3, from review round 2: `int()` refuses text of more than 4300 digits).
- Python's own error text (`JSONDecodeError`'s "Expecting value: line 1 column 1") is never sent.
- `Host.send` raises only `ValueError` for a refusal (checked: every path in `host.py:233-262` guards its types before
  using them), so the reason is always the host's own sentence, such as "core's capture_delay must be a whole number from 0
  to 30, not 99".

### `data_folder`'s description

`settings.yaml:9-11` becomes, as the parent decided:

> Folder for recordings and other collected data; empty means the LeafPeek folder. Nothing already there moves. On Windows,
> write it with / between folders.

The comment above `data_folder` in `settings/core.yaml` is made from the description (`settings.py`, `Setting.comment`), so it
says the same the next time the file is written. It is 154 letters, under the 200-letter limit (`settings.py:29`, `:254-255`).

### Documents

- `docs/displays.md`, "The view and the messages" (`:35-48`): the four new keys, each with what it holds, as above. "On a web
  page" (`:92-125`): LeafPeek's own page posts each message to `/send`, which answers 204, or 400 with the host's reason as
  plain text. The `G` row and `panel.html` text stay as they are.
- `README.md`, "Using LeafPeek from Python": `engine.state.reading`, one short example line or sentence.
- `docs/release-notes/upcoming/2026-12-16-the-view-s-additions-for-the-web-app-how-reading-goes-the.md`, for display authors:
  the new keys and `/send`'s reason; and, for players, the reworded `data_folder` advice.
- `docs/capabilities/apps/displays/description.md`: the capability record, as in "Capability changes".
- `docs/compatibility.md` does not change: nothing here changes what LeafPeek works with.
- `docs/design.md` does not change: no decision in it changes.

### Tests that change

Searched on 2026-12-16 for tests that compare a whole view, a plugin's whole entry, a view's set of keys, or the words of
`data_folder`'s description. Only these change:

| Test | What happens |
|---|---|
| `tests/test_host_settings.py:100` (`"double quotes" in` the comment above `data_folder`) | looks for "with / between folders" and checks "double quotes" is gone |
| `tests/test_settings.py:191` (the same, through `settings.render`) | the same |

Kept as they are, and checked to still pass:

- `tests/test_host.py:501` (`/send` with `[1` is 400): still 400. Its helper `ask` drops the body of an error answer
  (`tests/test_host.py:488-492`), so the new body checks go in `tests/test_web_page.py`.
- `tests/test_host.py:498` and `tests/test_web_page.py:25` (`/view` equals `host.view()` as JSON): both sides gain the keys.
- `tests/test_host_process.py:225` (`view["settings"] == {"text_size": 1, "font_set": "auto"}`): the core's `settings` key is
  unchanged.

New tests: the engine's `reading` in a test of the engine (driven by `Engine.process` with `Observation`s at chosen times, so
nothing waits), the view's new keys in `tests/test_host.py`, and `/send` in `tests/test_web_page.py`.

## Acceptance criteria

Each names the parent's criterion it makes exact. "Pictures at N a second" means observations with a picture, handed to
`Engine.process` with times `0, 1/N, 2/N, …` on the frame input's clock; no test waits for real time to pass.

**How reading goes (parent's 8)**

1. A new engine's `state.reading` is `waiting`, `None`, `None`.
2. With pictures at 4 a second from time 0: `per_second` is `None` for each picture before time 5, and `4` (`type(...) is int`)
   for the picture at 5.0 and every later one up to 10.0. `state` is `reading` and `reason` `None` throughout.
3. With pictures at 10 a second, `per_second` is `10` at time 6.0. After a picture at time 0 and then exactly 13 pictures
   whose times lie in (1, 6], the last at 6.0, that last picture gives `3`; with 12 such pictures, `2`; with 2, `0`.
4. As the first observation, each of the five reasons that are not brief (`window_gone`, `minimized`, `off_screen`,
   `permission_missing`, `stream_lost`) gives `no_picture`, that reason, `None`. After pictures at 4 a second up to 6.0, each
   of those five gives the same at 6.1. A picture after it gives `reading` with `per_second` `None` until 5 seconds after
   that picture.
5. `host.view()["reading"]` is `{"state": …, "reason": …, "per_second": …}` with `reason` as text (`"window_gone"`) or
   `null`, and `json.dumps(view, allow_nan=False)` works.
6. Two `json.dumps(host.view())` taken with no observation handled between them are equal. At pictures at 4 a second,
   `json.dumps(view["reading"])` after the pictures at 6.0 and at 6.25 are equal.

**Declarations, values and own pages (parent's 9)**

7. `view()["declarations"]` has the keys `"core"` and each plugin's name, in the order of `view()["plugins"]`, and nothing
   else.
8. On a host made with `local=True`, the core's list is the names in `leafpeek/host/settings.yaml`, in its order (10
   settings today). On one made without it, the list is exactly `text_size`, `font_set`.
9. Every setting in every list has exactly the keys `name`, `type`, `default`, `description`, `minimum`, `maximum`,
   `restart`, except the core's `font_set`, which also has `choices` equal to `["auto", "crossover", "windows"]` and equal to
   `list(glyphs.CHOICES)`. `capture_delay` (local host) has `minimum` 0, `maximum` 30, `restart` false; `text_size` has
   `type` `number`, `minimum` 0.6, `maximum` 2.5.
10. Each plugin's list begins with `started` and `shown` (both `boolean`), then its own settings in declared order. A plugin
    made for the test that declares a `local` setting lists it on a local host and not on another.
11. Each plugin entry has `settings`, equal to the values in its file, `started` and `shown` included. After `send` of a
    `setting` for one of its own settings, the next views show the new value in `settings` once the host has handled it.
12. Each plugin entry has `own_page`: `true` for `market_analyzer`, `false` for `progression_tracker` and `debugger`; `true`
    for a plugin made for the test with a `web/index.html`, and `false` for one without.
13. Every key the view had before this change still has the same value for the same host.

**`/send` (parent's 4)**

14. On the page served by `web_page.serve` for a local host, a `POST /send` with the right `Host` and `Origin` and the body
    `{"type": "setting", "owner": "core", "name": "capture_delay", "value": 99}` answers 400, `Content-Type`
    `text/plain; charset=utf-8`, with the body equal to the text of the `ValueError` that `host.send` raises for the same
    message.
15. A body `[1` answers 400 with the body "Not a message LeafPeek understands.". So does a request with no `Content-Length`,
    with `Content-Length: abc`, with `Content-Length: -1`, and with a `Content-Length` above 10,000 (`10001`, twenty 9s,
    5000 9s, and 5000 zeros then a 1); each of those answers within 2 seconds while the client keeps its connection open and
    sends no body. A `setting` message giving the core's `font_set` a value outside its `choices` answers 400 with
    "core's font_set must be auto, crossover or windows, not 'bogus'".
16. A message the host takes still answers 204; the 403 answers for a wrong `Host` or `Origin` are unchanged
    (`tests/test_host.py:500` passes as it is). `GET /` serves the same bytes as before this change.

**`data_folder` (parent's 10)**

17. `data_folder`'s description is exactly the sentence in "`data_folder`'s description", without "double quotes" or
    "single quotes". The comment above `data_folder:` in a newly made `settings/core.yaml` contains "On Windows, write it with
    / between folders." The tests at `tests/test_host_settings.py:100` and `tests/test_settings.py:191` check this.

**Documents and checks (parent's 34, for this child)**

18. `docs/displays.md` names `reading` (with its three states, the seven reasons and `per_second`), `declarations` (the seven
    keys and `choices`), a plugin's `settings` and `own_page`, and `/send`'s 400 with the reason. README names
    `engine.state.reading`. The release note named in "Documents" exists. The `apps/displays` capability record says the
    view carries these.
19. `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` and `tcw validate` pass.

**Brief failures (added by the orchestrator's comment on the spec)**

20. **A brief failure inside a run.** With pictures at 4 a second from 0 to 6.0, then a `timed_out` observation at 6.1:
    `reading` equals what it was after 6.0 (`reading`, `None`, `4`). A picture at 6.25 then gives `per_second` `4`, not
    `None`. Then `failed` observations at 6.5 and at `6.5 + FAILING - 0.25` leave `reading` unchanged. A `failed` at
    `6.5 + FAILING` gives `no_picture`, `CaptureReason.FAILED`, `None`, and is the same observation whose events hold the
    engine's notice ("No pictures of the game are arriving"). A picture after it starts a new run: `per_second` `None` for 5
    seconds. The test reads `FAILING` from `leafpeek.engine.loop`, so it follows the constant.
21. **A brief failure before any picture.** A new engine given `timed_out` at 0 and at `FAILING - 0.25` stays `waiting`; at
    `FAILING` it gives `no_picture`, `CaptureReason.TIMED_OUT`, `None`.

## Risks

- **A failure in every picture stays "waiting".** If handling every picture raises, `reading` never leaves `waiting`; the
  engine's own report says why in `notices` (`loop.py:262-266`). Accepted: "reading" would be false then.
- **Two meanings of "reading".** The taxonomy's **reading** is one reader's result; the view's `reading` is how reading goes.
  The documents say "how reading goes" each time, and the Python class takes another name.
- **Whole-number limits beyond 2^53.** A plugin may declare an `integer` limit or default of any size (`settings.py:262`, "any
  whole number may be a limit"). It reaches the view as it is; a JavaScript reader cannot hold it exactly. The host still
  checks every value sent, so nothing wrong is written; child 3's reader treats such a number leniently.
- **The view grows** by the declarations: a few kilobytes (the core's 10 settings, written as JSON with their seven keys,
  measured 2,560 bytes on 2026-12-16), read 5 times a second by the page. Small beside the 1 MB view at the limits the parent's plan measures.
