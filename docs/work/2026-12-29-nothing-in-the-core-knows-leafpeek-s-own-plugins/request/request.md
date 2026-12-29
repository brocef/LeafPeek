# Nothing in the core knows LeafPeek's own plugins

When all four plugins use only the kit, the core no longer needs to know which ones are LeafPeek's. The field `own` goes, and with it the last special access.

This is step 12 of the parent item. The spec there says it in section 9.

## What is wanted

- The field `own` goes from the manifest and from everything that asks for it: every picture, `report` in development mode, and which plugins keep data on a disk without locks.
- The core knows one thing only: that a plugin came with LeafPeek. It uses this for the sign on the overlay (`from`), for the plugin's place and room, for the order of starting, and for who is to blame for an end.
- `report` is asked of every plugin, in development mode alone.
- What served plugins inside the program goes: `rust/host/src/driven/direct.rs` and the crate `plugin`, as far as only they were used by ours. The Development plugin stays in local development as it is, and keeps what it needs.

## What proves it

- No `own` and no name of a plugin stands in `rust/host/src` and `rust/web/src`, outside of tests and but for `TURNED_OFF_ONCE`, which old settings files need (the parent's criterion 8). A test looks for them.
- All answer books of the host agree.

## When it can begin

After the Progression Tracker, the Debugger and the Market Analyzer have moved.
