# Spec: `leafpeek host-process`

## Capability changes

- New `host/process`: as a developer, I can run one player's host as a separate process that I drive through its
  standard input and output: pictures in, views out.

## Problem

`Host` (`leafpeek/host/host.py:25-75`) has `view()`, `send()` and `page()`, but only a Python program in the
same process can call them. Plugins already talk to the host through lines of JSON on pipes
(`leafpeek/host/plugins.py:151`), and the overlay can be driven through lines (`leafpeek overlay`,
`docs/displays.md`), but pictures are binary and large, so lines of text do not suit them.

## Goals

1. Any program that can start a process and write bytes can run one player's LeafPeek.
2. The process ends cleanly when its input closes, and plugins get their 2 seconds to save.

## Non-goals

As in the request: areas, kept pictures, and managing many processes.

## Design

`leafpeek host-process FOLDER [--plugins DIR ...]` runs `Host(PushInput(), FOLDER, plugins)`.

**Messages**, both ways: 4 bytes with the length of the rest (big-endian), 1 byte for the kind, then the content.

| Kind | Way | Content |
|---|---|---|
| `P` | in | a PNG picture of the game's window at full size, as `PushInput.submit` takes it |
| `M` | in | a display message as JSON, one that `Host.send` accepts |
| `G` | in | `{"plugin": name, "id": any}`: asks for that plugin's page |
| `V` | out | the view as JSON (`Host.view()`), whenever it changes, at most 10 times a second |
| `G` | out | `{"id": the same, "plugin": name, "html": the page}` or `{"id", "plugin", "problem": text}` |
| `E` | out | `{"problem": text}`: something sent in was refused, such as a picture that is not a PNG |

- A message longer than 64 MB, or of an unknown kind, ends the process with exit code 2 and an `E` message first,
  since what follows can no longer be trusted. Refused pictures and messages only give an `E`.
- The process takes its standard output for messages only: anything else that a library or a plugin's start-up
  might print goes to standard error instead.
- When its input closes it stops the host (plugins have 2 seconds to save) and exits with 0.

## Acceptance criteria

1. `tests/test_host_process.py` starts `python -m leafpeek host-process <tmp>` and sends PNGs of
   `frame_with("level-41")` (tests/test_status_bar.py): within 15 seconds a `V` message shows the picture's size
   (1366, 768) and the Progression Tracker with a **Start session** button.
2. The same test sends `{"type": "click", "plugin": "progression_tracker", "id": "Start session"}` as `M`; a later `V`
   shows the tracker running.
3. A `G` for `debugger` answers with that id and an HTML page; a `G` for an unknown plugin answers with a problem.
4. A `P` that is not a PNG and an `M` that `Host.send` refuses each give one `E`, and the process goes on.
5. Closing its input ends it within 3 seconds with exit code 0, and the tracker's `current.json` is in
   `<tmp>/plugin-data/progression_tracker/`.
6. A message that declares 100 MB ends it with exit code 2.
7. `check-rules`, the whole suite and `tcw validate` pass; `docs/displays.md` describes the messages.

## Risks

- A slow reader of the output blocks the process's writes; the views then wait, which only slows that player.
