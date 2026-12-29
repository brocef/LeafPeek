# The Debugger is written with the plugin kit

The Debugger moves from Rust to TypeScript and uses only the kit. It is the plugin that uses most of what is special today: every picture, every panel, and shapes that follow.

This is step 10 of the parent item. The spec there says what holds for each plugin in sections 5, 9 and 13.

## What is wanted

- `plugins/debugger/` with its manifest and TypeScript, and the built file in `plugins/built/`.
- It asks for `every_picture` in its manifest, as any plugin may. The field that lets only LeafPeek's own do so is no longer asked for it.
- `leafpeek run` starts the new one with Node. The Rust version goes in this item.

## What proves it

- All 1,676 messages of its answer book agree.
- The three tests that hold a plugin to the kit pass (the parent's criterion 7).
- With it and the Market Analyzer on, a plugin that reads nothing still gets nothing (the parent's criterion 9, whose test exists already).

## When it can begin

After steps 4b and 4d of the parent's plan, and step 2 of the overlay's item (`follows` for every plugin).
