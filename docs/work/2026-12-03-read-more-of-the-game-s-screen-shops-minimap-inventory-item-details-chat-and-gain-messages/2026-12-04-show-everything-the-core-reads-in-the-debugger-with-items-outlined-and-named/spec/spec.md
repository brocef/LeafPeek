# Spec: show everything the core reads in the Debugger, with items outlined and named

## Capability changes

- `tools/overlay` (changed): items are outlined and described, and the last events are listed.

## Problem

The Debugger draws one box around a whole window and says nothing about the items in it. Values do not say where an item is (`leafpeek/builtin/inventory.py`, `shop.py`, `descriptions.py`).

## Goals

Every value the core reads, and every rare event, can be seen in the Debugger.

## Non-goals

Other plugins' use of the items, and a way to choose which values are shown.

## Design

- Each item in `inventory`, `shop` and `descriptions` gets a `place` in its window.
- Each item is outlined on the game, with a number. The Debugger's panel lists the numbers with name, quantity, price and details. Texts beside the windows were tried first, and covered one another when a shop, the inventory and a description were open together.
- The panel also lists the last five events. Gains are left out, since they are shown where the game writes them.

## Acceptance criteria

1. On recorded pictures with a shop, the inventory and descriptions, each item has an outline that fits it and a line that says what it is.
2. An item that could not be read is red.
3. A test fails when a reader is added and the Debugger does not show it.
