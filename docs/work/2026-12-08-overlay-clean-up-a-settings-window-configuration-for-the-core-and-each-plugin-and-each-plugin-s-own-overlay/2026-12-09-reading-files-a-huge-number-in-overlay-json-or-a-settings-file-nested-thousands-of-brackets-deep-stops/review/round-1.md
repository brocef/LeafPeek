---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer), in a git worktree at d845228 with only this item's code patch applied.
The shared tree also held the scroll-position item's work.

## Checks

- Full suite: 1715 passed, 4 skipped. The implement round's 1739 included the scroll-position item's tests.
- The item's 31 tests pass in 1.7 s.
- check-rules exit 0; `tcw validate` clean.

## Criteria

- 1 to 11 met, each by its named test. Small gap: criterion 3's test does not check that the 99-deep value sits
  under the "not a setting of this version" comment.
- 12 met.
- capabilities.yaml declaring none is right, and the two docs/plugins.md sentences match the code.

## Trying to break `_shape`

Every limit landed exactly at depth 100 (accepted) and 101 (refused), for:
- lists, flow and block mappings, lists of mappings, and !!omap;
- an anchor met deep first and its alias shallow later, and the other way round;
- a list shared 50 times at different depths;
- merge-key chains: 49 links (100 deep) read, and 50 are refused.

Other probes:
- A self-holding !!omap or !!pairs is refused as holding itself.
- A self-holding !!set, or any list or mapping used as a name, is already refused by PyYAML, so a name can never be
  nested.
- A list shared 2,000 times gives no false "holds itself".
- Repeated aliases 400 deep are refused in 0.02 s.
- A 200,000-line shallow file: `_shape` takes 0.43 s, against PyYAML's own 17 s.
- Declarations 100 deep, or holding themselves, are left out with the plain message; 99 deep is kept.
- Write-back with open() and set() works for 99-deep lists, mappings, an alias chain and an !!omap, even in a thread
  already 150 calls deep.

## Findings

Belongs to this change: none.

Needs a separate change. This is already in HEAD without this patch, and the reviewer confirmed it there:
- `render` writes each name that is not a setting with its own `safe_dump`. If one list is shared between two such
  names, each line gets the anchor `&id001`, and the file written back cannot be read ("second occurrence"). The
  smallest case is `a: &x [1]`, `b: [*x, *x]`, `c: [*x, *x]`, then open().
- It is not a crash: the next check reports the file as unreadable and keeps its values. But LeafPeek's own write
  breaks the player's file.
- Added to the follow-up item on reading files.
