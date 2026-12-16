---
verdict: rejected
judges: 1
---

# Review round 1: the bold12 letters, at becaa61

**Who reviewed:** a separate read-only reviewer, run by the Mac session, that did not write the change. Its verdict was not
done, but close. The Windows session that wrote the change checked each finding against the repository and accepts all eight;
the fixes are in implement round 2.

**What it found sound:** no path leads to a wrong Equipment; bold14 and the Mac's reading are unchanged; the committed crops
are clean; samples go only to the data folder. The Mac's full suite on the branch: 4076 passed.

## Significant

1. **A debug folder is read as a samples folder.** `value_lines_from` took any folder holding a `.json` as kept samples. The
   debug folder keeps a `.json` beside each picture, so the command docs/recordings.md gives (`... samples\bold12 <data
   folder>\debug`) read none of the debug pictures and called each one an unreadable sample. A samples folder must be known by
   what its `.json` says (`key` and `texts`), with a test of a debug-style `.json` beside a frame. Accepted.
2. **Two capability records still say Windows bold12 is not learned:** item-descriptions (its Gaps) and description-font
   (its Gaps and description.md). Accepted.
3. **compatibility.md marks the Market Analyzer's verdict on a scrolled item Supported on Windows with no evidence.** The
   decision: test `verdict.judge` on a committed Windows crop whose stats read, and keep Supported only then; if no committed
   crop gives a verdict on a scrolled item, mark it Untested. Use the same mark in the spec in place of "Partial". Accepted.

## Minor

4. `loop.py`: the bold12 samples share the bold14 samples' try block and failure flag; give them their own, logging their own
   folder. Accepted.
5. Criterion 4's case "a total that is not base + change gets no candidate, and the run still writes the other lines'
   letters" has no test. Accepted (the total was not read at all; see implement round 2).
6. `ValueSamples.no_picture` is dead code. Accepted.
7. `_ink_touches_edge` can never fire beyond what the rest of rule D already excludes, and nothing finds the pointer's hand:
   drop the hand claim from the docstring and the spec. The risk behind it stays: a kept sample with the pointer over its
   value could make a run clash, so the clash message must name the sample files involved, with a test. Accepted.
8. Duplication: `value_lines` should share `_line` and `_equipment`'s parsing, and `ValueSamples` should share `Samples`'
   writing, keys and waiting, without changing bold14's behaviour. `value_labels`' choice of build stays (it is stricter than
   `verdict.item`), but the spec should say so in place of "as verdict.item decides". Accepted.

## Noted for later, not this change

A writer thread started again each frame on a read-only data folder; a missing source gives no message; test_font_sets
depends on `changes.json` having no windows overlay.
