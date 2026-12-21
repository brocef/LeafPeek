# Spec: more of the small bold letters on Windows

## Capability changes

- `reading/item-descriptions`: on Windows the stats of gloves, capes, and some tops and spears are read, not only those of hats.
- `tools/description-font`: no new behaviour; its gaps name the letters learned now.

## Problem

An equipment description is given with its stats only when every line reads. On Windows the word after "Type:" or "Attack Speed:" mostly did not, because its letters were not learned.

## Goals

- Learn every letter that today's 169 exact captures with an equipment description prove, with `description-font --letters bold12 --font-set windows`.
- Keep the lines it learned from as fixtures, so that the same letters can be learned again from the repository alone.

## Non-goals

- The learner and its rules do not change. A word that fits several ways stays unlearned.
- Names that do not read, and the digit 9 in the requirements. Both are only reported.

## Design

The sources are LeafPeek's own lossless captures of player shops (`browser-check/player-shops-20261219`, the `-own.png` files) and the debug pictures; never a browser's picture. For numbers, one line of each text is kept; for words, one of each item. Six whole descriptions are kept as the earlier 19 are: the reader's exact colours only, black elsewhere.

## Acceptance criteria

1. No letter known before is lost or changed, and no value that read before reads differently.
2. The committed lines alone teach exactly the letters in `windows/bold12.json`.
3. Every committed line reads as its text, or as nothing where a letter has one witness; never as another text.
4. At least 20 different descriptions that read are compared with their pictures by eye, changed stats included, and none is wrong.
5. No committed picture shows a player's name.

## Risks

- A wrong letter would give a wrong Type. The learner takes a letter only when two texts show it, or two items whose Type comes from the tables, and stops when two lines disagree.
