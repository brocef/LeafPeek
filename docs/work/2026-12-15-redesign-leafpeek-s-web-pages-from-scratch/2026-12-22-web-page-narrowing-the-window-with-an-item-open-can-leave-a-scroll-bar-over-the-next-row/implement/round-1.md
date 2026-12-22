# Implement round 1

Branch `chart-names`, worktree `.claude/worktrees/chart-names`. **Nothing was changed: no clean cure was found.**

## What was learned

- **It happens** in 3 to 8 of the same 60 changes of width, differently each time, on a page from a real host. A page with fixed data, never
  updated, did not show it in any of more than 500 changes.
- **What is wrong** is only the open row's cell: it is 1,216 pixels high where its parts need 1,246. The parts have their right heights,
  scroll bars included.
- **It puts itself right.** In all 6 cases looked at again 1.5 seconds later, while the host went on sending views, the height was right.
  So the request's "until the row is folded and opened again" holds only for a page that gets nothing new.

## What was tried

Times wrong of 60. As it is: 3, 4, 7, 8 and 8, and with the new chart 6 and 6. Counts below that range are not a cure either.

| Style | Wrong |
|---|---|
| Inner tables as plain blocks | 6 |
| Sections, parts and tables as plain blocks | 1 |
| The page's grids as plain blocks too | 9 |
| Inner tables as a flexible column | 6 |
| `contain: layout` on the parts; on the tables | 6; 4 |
| The parts as size containers | 3 |
| Inner scroll bars always shown | 3 and 6 |
| Tables at full height; the cell with a set height | 2; 8 |
| Another vertical alignment of cells | 7 |
| `overflow: hidden` on the parts | 6 |
| Parts as inline blocks; floated | 5; 1 |
| Parts and cell positioned | 3 |
| Separate table borders | 5 |
| `scrollbar-gutter: stable` | 60 (adds an upright bar) |
| Inner tables that do not scroll; with hidden scroll bars | 0; 0 |

The last two are never wrong, but the first cuts columns off and the second hides that there is more to see.

## What is left

- Accept it, since it passes by itself while LeafPeek runs; or
- lay an open row out as something other than a table's cell, which is a larger change to `Table.tsx`; or
- lay the row out again from a script after each change of width.

## Test result

No code was changed, so there is no test.

## What the plan or spec got wrong

Nothing found.

## Records changed

None. No rejection to answer.
