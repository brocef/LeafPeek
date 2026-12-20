# Spec: a name under a see-through window is not counted as a shorter item

Status: accepted as the orchestrator's request on 2026-12-19, which names the rule. Measured on Windows.

## Did it happen in play?

**No, in no recording on this computer.** In 2,298 own pictures (1,664 recorded, 634 single captures) LeafPeek reads 161 item lines. 9 have a name that ends a longer known one, all "Leaf" in
`win-fonts-gain-messages-1`. Each of the 9 was looked at: all say Leaf, on open ground, with nothing before it. The Mac's recordings were not searched for this.

## What happens

A window that lets about 30% show through leaves the beginning of a name too dark to be ink, so only the shorter name is taken for the text. `_doubtful` already looks whether a longer name can be there
(`_there`): half of the edge of its extra letters must be brighter than the place of their shadow. But it asks for 30% of the line's strength, which is just what the window leaves.

## The rule

`_there` asks for 15% of the line's strength (`FAINT`) instead of 30%. Nothing else changes: at least half of the edge (`MOST_THERE`), and the line is then not read.

The numbers are from the made lines: 43,416 places (as many as the letters can draw; 43,432 before the Windows "j" got wider), whole and with a window over the beginning of the name, Windows letters.

| | Before (30%) | With 15% |
|---|---|---|
| Wrong names, see-through window | 21 | **0** |
| Wrong names, solid window | 23 | 23 |
| Right lines, see-through window | 500 | 500 |
| Right whole lines | 19,203 | 19,203 |

10% and 20% give the same counts in every row, so 15% has room on both sides. The request expected 7 right lines to be lost. None is: that trial also refused a line when the longer name would be too wide
for the area, which `_there` does not, as the game shortens such a name.

## What stays wrong

- **A solid window** shows nothing of the letters, so 23 wrong names stay there. Refusing every name that ends a longer one would end that, and lose 298 right lines of 11,160. It is not done. The
  capability keeps this gap. The mouse pointer over a beginning is the same case.
- A longer name that the tables lack cannot be looked for.
- A scrap that is no item ("eaf") can still be read under a window. It is never counted: after two equal readings it is told as `item_not_in_table`, as before.

## Acceptance criteria

1. Under a see-through window (30%) ending at any column of the name, no other known name is read, at strengths 0.6 to 0.93, with both sets of letters.
2. On the made lines: no wrong name behind a see-through window, and at most 10 right whole lines lost.
3. Every reading of this computer's recordings and of the 240 kept browser pictures is as before, or each change is listed.
4. The shorter name alone beside a window, see-through or solid, is read, also on ground with a pattern.
5. Each part of the rule, broken once, fails a test.
6. The mean time of the whole analysis over the 120 pictures is at most 5% more.

## Not part of this

`leafpeek/platform/`, `Gains`, EXP and meso lines, and the reading of a browser's pictures, which has its own check for longer names.
