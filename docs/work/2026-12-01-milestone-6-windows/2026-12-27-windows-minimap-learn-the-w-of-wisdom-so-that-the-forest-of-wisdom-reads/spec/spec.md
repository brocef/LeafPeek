# Spec

## Capability changes

Changed: `reading/more-panels`. On Windows one more map's title reads from the open minimap.

## Problem

Windows draws the W and the i of "Wisdom" touching, and no picture had taught that pair, so "The Forest of Wisdom" gave no map.

## Goals

- The title reads on Windows.
- No other title reads differently.

## Non-goals

- The other letters still missing; `tasks/win-minimap-letters.yaml` asks for them.

## Design

`leafpeek minimap-font --font-set windows` learns the entry "Wi" from the two stored pictures, by the rule for letters that touch (design section 9).

## Acceptance criteria

1. The cut of one of the pictures reads "Victoria Road", "The Forest of Wisdom".
2. No title of the table reads as another with the new letters.
3. Over all stored minimaps nothing changes but the two pictures.

## Risks

- None known beyond those of every learned letter: a wrong title typed by a person. The picture shows the title in full.
