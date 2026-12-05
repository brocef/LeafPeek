# Milestone 0: investigation and recording tools

## What and why

Before any reading code is written, LeafPeek needs (1) tools to capture, save, replay, label and inspect
frames of the game, and (2) facts about how the game actually draws its interface on this Mac, checked against
real frames rather than taken from the reference project. Every later milestone builds on both: templates and
tests come from the recordings, and the reading design rests on the findings.

This milestone is an **epic with three parts**, as the project owner decided on 2026-12-01:

1. **Recording tools**: `leafpeek record` (the recording format of design section 14.2), `leafpeek doctor`
   without readers, `leafpeek label`, and the replay source.
2. **Investigation findings**: `docs/findings-m0.md`, answering the ten questions of design section 17, each with
   its evidence (frames or recordings where the question is about what the game draws; logs, timings or written
   notes otherwise).
3. **Frame collection**: the lossless frame collection of design section 14.1, labelled for the status bar.

Parts 2 and 3 need the tools from part 1.

## Product changes

- Developers can record the game window losslessly, with capture failures and window events, replay a recording,
  label recorded frames, and run a doctor check of permissions, window, drawing size and capture.
- A findings note and a labelled frame collection exist for later milestones.
- No reading of game values yet; every capability for reading stays Missing.

## Out of scope

- Any reader, display-mode detection or font-set detection (milestone 1).
- The frame stream over a network and the capture agent (milestone 4); the recording format is designed so the
  stream can reuse it later.
- **Window sizes 1440 pixels tall or more** (UI Size Ideal at 2×, and Default at 1.875×). The project owner's
  displays cannot show a window that tall at the current CrossOver setting. The project owner has access to other
  monitors but does not consider this a priority unless a finding shows it matters. Milestone 0 records what this hardware
  allows and lists the 1440-tall combinations as not yet collected.

## Constraints

- The rules of design section 2: pictures and the window list only; nothing that touches the game process, its
  files, its input or its network traffic. No game files are changed.
- Mac only (macOS 26, CrossOver), Python 3.14 on this machine.
- **Recordings need the project owner to play the game**; LeafPeek can never control it. The project owner
  plays short sessions that Claude describes in advance; Claude drafts the labels from the frames, and the
  project owner spot-checks them.
- Whole frames show other players' names and chat: they stay out of the repository (design section 14.5).

## References

- `docs/design.md` — the design; section 17 gives the milestone's questions and "done when", section 14 the
  recording format and frame collection, section 5 capture on Mac.
- [Maple-Classic-Exp-Overlay](https://github.com/beanguri/Maple-Classic-Exp-Overlay) — the reference project;
  question 10 lists the game situations its code handles, and its `ui_layout.py` and `filter_ui.py` describe the
  display settings to check.
- `docs/design.md` section 16.1 — cozy.markets and meso.watch, other screen readers of this game; ideas only, no
  code can be reused.
- Asked for other reference material; none provided.

## Origin

Milestone plan in docs/design.md section 17, turned into work items at the project owner's request (2026-12-01).

## Added 2026-12-01

The project owner asked for data collection to be a structured process, so data can be collected quickly and
used for development: LeafPeek should have a **data collection mode** that runs against the game window on the
local machine and takes the pictures itself, guiding the player through each step, rather than the player
following written instructions and typing notes. (Pictures were always to be taken automatically by
`leafpeek record`; this adds the guidance, checking and sampling around it.)
