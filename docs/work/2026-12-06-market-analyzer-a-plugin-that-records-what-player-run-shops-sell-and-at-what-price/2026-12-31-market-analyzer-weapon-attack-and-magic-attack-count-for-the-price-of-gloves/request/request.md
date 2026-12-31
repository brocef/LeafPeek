# Market Analyzer: Weapon Attack and Magic Attack count for the price of gloves

Gloves with 10 attack and gloves with none share one market value today, if their other primary stats and their slots left are the same. Scrolls add both kinds of attack to gloves, and attack is what many players buy them for.

The owner decided on 31 December 2026: both count.

## Product changes

- Gloves whose Weapon Attack or Magic Attack differs are in different price groups. Their market values, the percents beside a shop's rows and an item's details follow from that.
- What was read already is sorted anew by itself, since nothing of a group is stored.
- Some gloves then have too few shops for a value. They show what there is, as other equipment does.

## Where

- `rust/market/src/groups.rs`, the line "Gloves" of `PRIMARY`: the stats of all armor, and these two.
- `docs/design.md`, the list of primary stats. The capability and the release note, if they name the list.
- The answer books hold what version 0.3 answered. No line of them changes; where an answer now differs, the comparison names it with its reason (CONTRIBUTING.md, "Answer books").
- A test: two pairs of gloves that differ in Weapon Attack alone are in two groups, and the same for Magic Attack.

It is made in the Rust version now, so that the move to TypeScript takes it over.

## Out of scope

Accuracy on gloves and Evasion on shoes stay as they are, until the owner decides on them.

## Constraints

- Nothing stored changes, and no line of the answer books that Python wrote.
- The Market Analyzer in TypeScript must answer the same, so the book `market-played` has to show the change.

## Origin

Found while the spec of the scrolling planner was written, on 31 December 2026.

## References

- `2026-12-31-market-analyzer-a-planner-says-the-cheapest-way-to-scroll-any-piece-of-equipment-to-the-stats-you-want`, its Risks: where this was found.
