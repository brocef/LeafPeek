# Spec: name the items that dropped, with meowdb's numbers

## Capability changes

- `tools/items` (new), `helpers/gain-messages` (changed: whole names, for items in the table).

## Problem

The game shortens long item names, and an item has no number that other tools share.

## Goals

Whole names and NiaDB's numbers for items that were seen, and a list of the others.

## Non-goals

Copying NiaDB's list, which needs their permission. Looking anything up while running.

## Design

`leafpeek/tables/items.json` holds each item with the page it came from. A shortened name is matched only as it was written down in the table, never by its first letters, because the table is not complete.
`item_gained` events carry the name and the number (`id`). The overlay notes unknown items in the data folder.

## Acceptance criteria

1. The three shortened names in the recordings come out whole, with their numbers.
2. A shortened name that could be two items is not guessed.
3. An unknown item is listed once, until it is in the table.

## Risks

Another item can be shown the same way as one in the table. docs/items.md says what to check before adding one.
