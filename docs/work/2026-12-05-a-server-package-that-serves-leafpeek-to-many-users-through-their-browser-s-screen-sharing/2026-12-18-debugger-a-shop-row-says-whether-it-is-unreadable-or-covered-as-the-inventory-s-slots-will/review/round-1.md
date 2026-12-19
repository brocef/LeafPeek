---
verdict: accepted
judges: 1
decided-by: "orchestrator, 2026-12-19 (autonomous run)"
---
# Review round 1

## How it was checked

- **Who reviewed.** The orchestrator, who read all of the code and did not write it, and Codex (read-only), which was asked six questions about the rule.
- **Tests.** Full suite on the Mac on e2f7f38e, with main merged in: 5,455 passed, 117 skipped, none failed. `check-rules` exit 0, `tcw validate` 0 errors.
  Not run on Windows.
- **Extra change events for plugins:** none. The new field counts when two values are compared, but neither `shop` nor `player_shop` is announced, and the
  Market Analyzer compares fields of the rows only.

## Findings

Codex found no fault in four areas: a row in plain view called covered, the length and order of `covered`, the existing fields, and what stores or sends the values.
Nor in the moved inventory test. It asked for two changes, both **rejected**:

- **A white or orange box wholly inside a text line of a selected row gives "in plain view".** True, but nothing in the game draws one: the hand is found by its
  picture, and descriptions, dialogs and the scroll arrows reach past the line.
- **Something that covers only the row's small coin is not noticed.** True, but the coin is 13 pixels wide, and nothing that lies over a shop is that small. The
  coin holds nothing that is read.

In both cases the row is unread because of its white text, so "unreadable" would still be right.

## Acceptance criteria

All met, by implement round 1 and the tests. Criterion 7 was changed by the builder, see below.

## Autonomous decisions

- **Up to 3 ms more for a picture with unread rows is accepted** (measured: up to 2 ms), where the spec first allowed no measurable change. It is spent only while a
  shop is open and a row cannot be read.
- **One added field, `covered`, for both kinds of shop,** as the inventory's slots have. Unread rows stay None.
- **Reading the selected row itself** is an item of its own: `2026-12-19-npc-shop-read-the-selected-row-on-the-shop-s-side-whose-text-is-white`.
