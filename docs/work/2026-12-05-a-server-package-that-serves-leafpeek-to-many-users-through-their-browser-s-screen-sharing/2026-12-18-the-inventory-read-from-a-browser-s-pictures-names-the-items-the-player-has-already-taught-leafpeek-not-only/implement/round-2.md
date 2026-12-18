# Implement round 2

On the same branch and worktree as round 1, after 1fa73cf9. It is not merged. It corrects one wording that the code review found
untrue. Only documents and comments change; nothing LeafPeek does is different.

## What was wrong

The branch said that an unnamed slot with `covered` False holds an item LeafPeek does not know. In a browser's pictures an item that
LeafPeek does know can also stay unnamed in plain view:

- under a cooldown's band (five of eight real cooldown pictures of "Return Scroll to My Home", as the review measured);
- when it looks too much like another item (Fire Boar's Tooth and Wild Boar Tooth).

## What was done

These now say that the item is in plain view but LeafPeek could not name it, and why that can be:

- `docs/plugins.md`, `docs/design.md`, the release note, and the description of the capability `reading/inventory`;
- the comment on `Slot.covered` in `leafpeek/builtin/inventory.py`, and the class's own description above it;
- `spec/spec.md`, decision 4, which did not make the claim but did not rule it out either.

The rest of the branch's difference was searched for the same claim, and nothing else made it. The Debugger's label stays "unknown":
it does not say that the item is missing from LeafPeek's tables.

## Test results

- `tests/test_inventory.py`, `tests/test_debugger.py` and `tests/test_ui_parts_host.py` (it reads `docs/plugins.md`): 424 passed.
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- Not run: the whole suite, since no behaviour changed.
