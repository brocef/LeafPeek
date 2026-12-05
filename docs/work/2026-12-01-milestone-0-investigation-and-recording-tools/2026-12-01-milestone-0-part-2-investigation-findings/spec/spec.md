# Spec: Milestone 0 part 2 — investigation findings

This part uses the epic's spec, `leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools` (its
`spec/spec.md`), which the project owner approved on 2026-12-01. This document says which parts apply here, and what
part 1 changed.

## Capability changes

None. Storing each capture's duration is a detail of the recording format, not something new a user can do.

## Problem

As in the epic's spec: the design takes facts about the game's drawing and about macOS on trust.

## Goals

The epic's goal 9, `docs/findings-m0.md`, and the design changes it requires.

## Non-goals

The epic's non-goals, and the frame collection (part 3).

## Design

The epic's Design sections "Findings" and "Sessions the project owner plays", and these additions:

- **Capture durations.** A recording's `frame` entries do not say how long the capture took
  (`leafpeek/frames/recording.py`, `RecordingWriter.frame`), so question 8 could not be answered from a recording.
  A `frame` entry gains an optional `took`: the seconds the capture call took. Readers of recordings accept entries
  without it.
- **Notes in guided sessions.** `leafpeek collect` takes any typed line as "end this step early", so a macOS
  permission reminder that appears during a session is written down afterwards, not typed during it.
- **Handed over from part 1** (this item's comment of 2026-12-02): whether capture sees a full-screen game in its own
  desktop Space, whether a full-screen window's drawing area has no title bar, and that frames taken while the window
  animates have sizes that are not game sizes, so anything reading frames must skip them.

## Acceptance criteria

The epic's acceptance criteria 10 to 12.

## Risks

The epic's risks on the game's window under CrossOver (full screen in its own Space), the macOS permission reminder, and
the project owner's time to play.
