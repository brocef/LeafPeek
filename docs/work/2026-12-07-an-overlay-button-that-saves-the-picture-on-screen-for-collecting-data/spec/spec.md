# Spec: an overlay button that saves the picture on screen

## Capability changes

- **Changed:** `leafpeek.capabilities/apps/overlay` (Draw on top of the game). The overlay of `leafpeek run`
  gains a Capture button that saves the picture of the game at that moment.

## Problem

Pictures for new templates come from recordings: about 300 MB a minute, which must then be searched for the
right frames (docs/recordings.md). The only ways to start one today are `leafpeek run --record` (everything,
until it stops; `leafpeek/tools/run.py:19`) and the automatic recordings of some moments
(`leafpeek/host/diagnostics.py:97-102`). A trip to collect the minimap's missing letters was lost on 2026-12-07
because neither was running.

## Goals

1. One click on the overlay saves the game's latest picture, whole and lossless, as a recording of one frame in
   the recordings folder (`data.recording_path`, `leafpeek/frames/data.py:22`), so that every existing tool that
   reads recordings (`leafpeek minimap-font`, `recording list`, `recording describe`, replay) reads it unchanged.
2. The overlay says, for a few seconds, the name it was saved under, or why nothing was saved.
3. Clicking several times in one second saves each picture under a name of its own.

## Non-goals

- Labelling the picture at the click; the owner says afterwards what it shows (`recording describe`).
- The browser app and the overlay for a host elsewhere (request, Out of scope).
- Saving a picture of the whole screen: the picture is the game's window, as LeafPeek takes it.

## Design

- `Clips` (`leafpeek/frames/clips.py`) already keeps the pictures of the last 10 seconds, with `latest`
  (`clips.py:47-50`). It gains `capture()`, which takes the newest kept observation that has pixels and writes
  it as a recording named `capture-YYYYmmdd-HHMMSS`, with `-2`, `-3` … added when the name is taken. The folder
  and its header are made at once, on the caller's thread, so that two clicks cannot choose the same name; the
  PNG is written on a thread of its own, since writing a large picture takes longer than the overlay may wait
  (the reason `save_picture` uses a thread, `diagnostics.py:69-79`). The header's notes say it was saved with the
  Capture button.
- What happened is kept as a message: "saved capture-…", "capture-… could not be written: …", or "there is no
  picture of the game to save". `Watcher.notice` (`diagnostics.py:90-92`) shows it for 5 seconds; a recording
  being saved or a failed one still shows otherwise, as now.
- `Screen` (`leafpeek/host/screen.py:47`) takes an optional `capture` action. When given, its toolbar has a
  **Capture** button before **Shut down** (`screen.py:117-119`); when not (`leafpeek overlay`,
  `leafpeek/tools/overlay.py:28`), the toolbar is as now. `leafpeek run` passes `clips.capture`
  (`run.py:24-26`).
- The overlay is not in LeafPeek's pictures (`leafpeek/overlay.py:4`), so the button is not in the saved
  picture. The button sends nothing to the game (design section 2).

## Acceptance criteria

1. With a `Screen` given a `capture` action, the toolbar has a button whose text is `Capture`, placed after the
   plugins' on/off buttons and before `Shut down`, and pressing it calls the action once. Without one, no
   `Capture` button exists.
2. After pictures have been taken, `capture()` makes a recording `capture-…` in the recordings folder whose
   entries are a header and exactly one frame, whose PNG has the same pixels as the newest kept picture.
3. Three calls of `capture()` within one clock second make three recordings with three different names.
4. With no picture kept, or only capture failures kept, `capture()` writes nothing and its message says there is
   no picture to save.
5. When the PNG cannot be written, the message names the recording and the error, and nothing is left
   half-written that `recording list` shows as a good recording *(the folder is removed)*.
6. `Watcher.notice` shows the capture's message for 5 seconds after it, then returns to what it shows now.
7. `leafpeek minimap-font --title capture-NAME STREET NAME --dry-run` reads a saved capture (checked in QA with a
   real one).
8. `docs/plugins.md`, `README.md` and `docs/recordings.md` mention the button.

## Risks

- A capture during a capture failure saves an older picture (up to 10 seconds old). The newest picture with
  pixels is the best there is; the message gives the name, and the frame's time is in the recording.
- Captures pile up in the recordings folder: each is one PNG of a few megabytes. docs/recordings.md's sorting
  applies to them like any recording.
