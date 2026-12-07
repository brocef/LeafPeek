# Implement, round 2

For review round 1:

- `capabilities.yaml` now declares `helpers/gain-messages`, `tools/overlay` and `reading/learned-items`, not
  `reading/more-panels` (that one belongs to the minimap item). The spec's Capability changes are corrected.
- `helpers/gain-messages` Gaps: a name the item table lacks is told as `item_not_in_table` and not counted.
- `tools/overlay` description: the pictures of the message area (and the Capture button, from the other item).
- `reading/learned-items` description: names the tables lack are recorded from shops and descriptions only.
- The weak assertion in `test_a_fresh_line_of_another_kind_is_told_as_unread` now checks the read line too.
- Filed: `2026-12-07-read-item-names-whose-words-start-with-a-lowercase-l-such-as-blue-one-lined-t-shirt-in-gain-messages`.

`tests/test_gain_messages.py` 82 passed.
