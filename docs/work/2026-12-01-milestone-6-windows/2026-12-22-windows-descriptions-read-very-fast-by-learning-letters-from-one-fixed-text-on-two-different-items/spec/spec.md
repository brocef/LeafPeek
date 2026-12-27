# Spec

Written on 2026-12-26, after the change, from the request, the plan and the commit be5fae40; the item's records had been left at the request.

## Capability changes

Changed: `reading/item-descriptions`. On Windows the Attack Speed "Very Fast" reads, and with it the whole description of those weapons.

## Problem

A letter is learned only when two different texts show it. "V" and "y" of the small letters stand in one text of the game alone, "Very Fast", so the 12 weapons with that speed never read in full.

## Goals

- "Very Fast" reads on Windows.
- The rule against a wrong label stays as strong for every other line.

## Non-goals

- Checking the speed against the item data.
- Any other letter not learned yet.

## Design

An Attack Speed is one of five fixed texts. Its letters may be learned from one text when lines of at least two different items show the same ink and the letters known leave one of the five, in one way (`_one_speed` in `leafpeek/tools/description_font.py`). The learner says which letters it learned so. Every other line keeps the rule of two texts.

## Acceptance criteria

1. "Very Fast" reads on a Bazlud and a Sai from the owner's pictures.
2. One item alone, the same item twice, or a line without an item teaches nothing; nor do two items whose ink differs, another line with one text, or a speed that is still open.
3. The learner names the letters, the text and the number of items.
4. No other reading of the kept pictures changes.

## Risks

- Both items could show the same wrong label. The text must fit one of five speeds in one way only, which leaves no other label.
