# Spec: `leafpeek recording info` reads a header that names `maplesyrup`

## Capability changes

None. The change mends `leafpeek recording info` so that it works on recordings it already should read; no capability is
added, changed or removed, and no taxonomy term changes. `capabilities.yaml` declares nothing.

## Problem

A recording's first line is its header. Today's writer names the program under the key `leafpeek`
(`leafpeek/frames/recording.py`, line 71). Recordings made before the project was renamed name it under `maplesyrup`
instead, with the version `0.0.1`.

`summarise` in `leafpeek/tools/info.py`, line 33, reads `header['leafpeek']` with no fallback, so on such a recording
`leafpeek recording info` stops with `KeyError: 'leafpeek'` and a traceback. `_run` (lines 189-204) catches only
`RecordingError` and `FileExistsError`, so the error reaches the person.

**How many recordings it hits.** In the Mac's data folder on 2026-12-21, 28 of the 86 recordings' headers name
`maplesyrup`, including `m0-p2-dell-2-2026-12-03`. The key sets of all 86 headers differ only in that key and in the
optional `category` and `cut_from`: every header has `type`, `format`, `created`, `clock`, `platform`, `os` and `notes`.

**A cut keeps the old key.** `cutting.cut` copies the source's header and adds to it (`leafpeek/frames/cutting.py`,
lines 33 and 45), so a part cut from an older recording names `maplesyrup` too, and `recording info` fails on it in the
same way.

## Sweep: every reader of the header

`grep -rn 'read_entries\|entries\[0\]\|header\['` over `leafpeek/` and `tools/`, then a check of each header reader.
The web code under `web/` reads no recording. Only `leafpeek/tools/info.py`, line 33, reads `leafpeek`, and only it
indexes the header without a fallback (`created` and `platform` on the same line):

| Reader | What it reads from the header | On a `maplesyrup` header |
|---|---|---|
| `tools/info.py:33` (`recording info`) | `created`, `leafpeek`, `platform` by index | **fails** |
| `tools/info.py:41-46` | `category`, `cut_from`, `notes` with `get` or `in` | fine |
| `frames/cutting.py:33-52` (`recording cut`) | copies the whole header | runs; the part keeps `maplesyrup` |
| `frames/cutting.py:82-86` (`recording list`) | `category`, `notes` with `get` | fine |
| `frames/cutting.py:66-72` (`recording describe`) | writes `about.json` | fine |
| `engine/inputs.py:135-136` (`read`, `events`, and replays through `tools/following.py`) | `platform` with `get` | fine |
| `frames/replay.py:52-60`, `tools/moments.py` (`recording moments`) | skip the header | fine |
| `frames/labelling.py:100-101` (`label`) | `notes` with `get` | fine |
| `frames/keeping.py:150-170, 276` (sorting recordings) | `category`, `notes` with `get` | fine |
| `host/collecting.py:54-56`, `devtools/development/tasks.py:139-142` (collection results) | `type`, `notes` with `get` | fine |

**Evidence.** Run on 2026-12-21 on a copy of the first 10 frames of `m0-p2-dell-2-2026-12-03` (its header unchanged),
in a scratch data folder so that nothing was written in the owner's:

- `recording info`: `KeyError: 'leafpeek'` at `info.py`, line 33, exit 1. The same on the real recording, read in place.
- `recording list`, `recording moments`, `recording describe`, `read`, `events`: each ended with exit 0 and its usual
  output (`read` and `events` read level 41, the name and the map from the first frame).
- `recording cut` made a 6-frame part, exit 0; its header still names `maplesyrup 0.0.1`, and `recording info` on the
  part fails with the same `KeyError`.

The Debugger plugin reads no recording itself; it sees replays only through the engine (`engine/inputs.py`).

## Goals

- `leafpeek recording info` summarises a recording whose header names `maplesyrup`, saying which program and version
  made it and that `maplesyrup` is LeafPeek's earlier name.
- The same for a part cut from such a recording.
- When a header lacks the program, `created` or `platform`, the summary says that the value is unknown instead of
  stopping. No header that `read_entries` accepts makes `recording info` stop with a traceback.

## Non-goals

- Rewriting the old recordings' headers, or making `recording cut` rename the key. The owner's recordings stay as they
  are, and a cut stays a faithful copy of its source's header.
- Other damage to a recording: a line that is not JSON, a wrong `format`, a missing `recording.jsonl`. `read_entries`
  already turns these into a `RecordingError`, which `_run` prints as `error: ...` (`frames/recording.py`, lines
  147-165).
- Body entries missing fields (a `frame` without `drawing`, for example). No recording in the data folder has one, and
  the request is about the header.
- Any change to what the writer puts in a header.

## Design

- `summarise` reads the program from the header: `leafpeek` when present; otherwise `maplesyrup`, shown as
  `maplesyrup <version> (LeafPeek's earlier name)`; otherwise "an unknown program".
- `created` and `platform` are read with a fallback of `unknown`.
- The rest of the summary is unchanged. On a header that names `leafpeek`, the `created:` line reads exactly as today.

## Acceptance criteria

1. On a recording made by `RecordingWriter` whose header line is then rewritten to name `"maplesyrup": "0.0.1"` in place
   of `leafpeek`, `leafpeek recording info <path>` exits 0, prints no traceback, and prints the line
   `created: <created> by maplesyrup 0.0.1 (LeafPeek's earlier name) on <platform>` and the usual `frames:` line.
2. On a part cut with `recording cut` from such a recording, `recording info` exits 0 and prints the same `by maplesyrup
   0.0.1 (LeafPeek's earlier name)` text.
3. On a header with neither `leafpeek` nor `maplesyrup`, and without `created` and `platform`, `recording info` exits 0
   and prints `created: unknown by an unknown program on unknown`.
4. On a recording made by today's writer, the `created:` line is `created: <created> by leafpeek <version> on
   <platform>`, as before; the existing tests in `tests/test_replay.py` pass unchanged.
5. The tests for criteria 1-3 fail on the code before the change.
6. Run on the owner's `m0-p2-dell-2-2026-12-03` (read only), `leafpeek recording info` exits 0 and names
   `maplesyrup 0.0.1`.

## Risks

- **Another old key turns up.** Only `leafpeek` and `maplesyrup` are seen in the data folder today; any other name falls
  to "an unknown program", which is still a summary, not a crash.
- **A later reader indexes the header again.** The sweep above found none other today; the test with a bare header
  (criterion 3) covers `recording info` only.
