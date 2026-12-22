# Spec: a scroll bar over the next row after the window is made narrower

## Capability changes

None.

## Problem

With a row open and scroll bars that take up room, making the window narrower can leave the open row 30 pixels too short: the height of the
scroll bars of the two tables inside it. The last bar then lies over the next row.

## Goals

Find out whether the style sheet can cure it cleanly, in about an hour of work.

## Non-goals

A script that lays the row out again after each change of width.

## Design

None chosen: see implement round 1. No style that keeps the inner tables scrolling cured it.

## Acceptance criteria

1. In 60 changes of width, no scroll bar inside an open row ends below the row. **Not met.**

## Risks

Low: the row is put right when the page next changes.
