# Spec: learn new items by themselves and note each one once

## Capability changes

- `reading/learned-items` (new): new items are recorded once and recognised from then on.
- `reading/inventory` (changed): items whose picture was learned have a name.
- `tools/items` (changed): items from shops, descriptions and the inventory are listed too.

## Problem

Only items from gain messages were noted, in a list of their own, and a picture in the inventory got its name only when somebody ran `tools/learn_pictures.py` or added it by hand. Readers keep nothing between pictures (design 6.4), so they cannot learn.

## Goals

Each new item is recorded once, wherever it is seen first. A picture that was seen with its name is recognised from then on.

## Non-goals

Maps, monsters and letters. Looking things up. Prices and stats.

## Design

- A step in the engine after the readers (`leafpeek/engine/learning.py`), with a folder of its own (`leafpeek/tables/seen.py`). An engine without that folder learns nothing.
- A shop row shows a name beside a picture. A description shows the picture at exactly double size: on the recording, its solid pixels match the inventory's exactly.
- The same item is recognised by its name, where a shortened name counts as the whole one, or by its picture's fingerprint.
- The frame around a slot shows whether something covers the item. Nothing is learned from pictures while a description is open.

## Acceptance criteria

1. On `auto-session-20261204-105026`, with the table of pictures left out, at least 40 pictures get a name, none a wrong one, and nothing is recorded that is not an item.
2. The same item seen in a message, a shop and a description is recorded once.
3. An item learned in a shop has its name in the inventory, also after a restart.
4. A full disk or a mistake in this step does not stop the reading.

## Risks

- Two items with the same picture: the first one seen gives its name until the second is seen.
- Skills also have descriptions. Names are therefore only taken from descriptions while the inventory or a shop is open, which can still let one through.
