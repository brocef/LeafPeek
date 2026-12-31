# Spec: Weapon Attack and Magic Attack count for the price of gloves

The owner decided this on 31 December 2026. This spec says what follows from it.

## Capability changes

None in the records. `plugins/market-analyzer` says "the same primary stats", and the term `price-group` says "as listed in the Market Analyzer for each kind of equipment". Both stay true.

## Problem

- A price of equipment counts only among pieces of one price group: the item, the total of each primary stat, and the enhancements left (`rust/market/src/groups.rs`, `group`).
- The line "Gloves" of `PRIMARY` in that file has the stats of all armor: STR, DEX, INT, LUK, Critical Rate, Critical Damage.
- Four scrolls add 1 to 4 Weapon Attack to gloves, and four add 2 to 8 Magic Attack. So gloves with 10 attack and gloves with none are one group today, once their other primary stats and their enhancements left agree.

## Goals

1. Gloves whose Weapon Attack or Magic Attack differs are in different price groups.
2. The player can read which piece a price is of: the attack stands in the group's name.
3. It holds for all that was recorded already.

## Non-goals

- Accuracy on gloves and Evasion on shoes. The owner has not decided on them.
- The other kinds of equipment.
- How many shops a value needs. It stays 3.
- The Market Analyzer in TypeScript. It takes the change over through the book `market-played`.

## Design

### The list

The line "Gloves" gets Weapon Attack and Magic Attack.

**They stand first in the line,** before STR. The line's order is the order of the words beside a row. "4 attack, crit 1, 3 left" is clear, and "crit 1, 4 attack, 3 left" can be misread, since nearly all gloves have a critical rate. The order changes no price.

### What a player sees change

| Place | Change |
| --- | --- |
| Beside a shop's row | The market value and the percent are of gloves with the same attack. Until 3 shops sold such a pair, the row has the pair's name and its few prices: `10 attack, crit 1, 0 left` |
| `clean, average` | No change. No gloves of the equipment table have an attack of their own, and a scroll that adds one uses up an enhancement |
| An item's details | "Prices by stats" has a line for each attack that was seen, and "Or change one number" has rows for Weapon Attack and Magic Attack |
| The list of items | It has the prices of the clean, average pair, as before |
| Beside the window "To sell" | The values of gloves with the same attack, or their name |
| `hover to check` | No change. It goes by whether the item takes scrolls and whether its stats were read |
| "Cost to make" and `leafpeek price` | No change. They go by the clean pair's price and the scrolls' prices, and ask for no price group |

A pair whose stats were read without an attack has 0 of it, as with every other stat.

### Values that go

Some gloves lose a value that they show today, since fewer than 3 shops had just that kind. They then show the few prices there are, as other equipment does.

### Stored records and answer books

- Nothing of a group is stored. The stats that a hover read are, so the records are sorted anew by themselves.
- **Python's books** stay as they are. Each difference is named in `rust/dev/src/otherwise.jsonl` with its place, both values and the reason. The comparison of `market-visits` does not read that list yet, and will. Two answers hold every record of an item, some 700,000 letters together: they are named by a checksum, with a word on what differs.
- **`market-played`** is not Python's. It is written anew after a look at each difference. A new evening in it shows gloves that differ in one attack alone, so that the version in TypeScript must have both.

## Acceptance criteria

1. Two pairs of Work Gloves alike in everything but Weapon Attack are in two price groups. The same for Magic Attack.
2. Two pairs alike in all primary stats and the enhancements left share one group, also when their Accuracy or Weapon Def. differs.
3. The words beside a row for Work Gloves with 10 Weapon Attack and nothing left are `10 attack, crit 1, 0 left`.
4. No gloves of the equipment table have an attack of their own.
5. Without the change the tests of 1 and 3 fail. With either attack alone taken out of the line, the tests and the comparison with `market-played` fail.
6. All answer books agree. No file of a Python book changes, and each case that differs is named with its reason.

## Risks

- **Values become fewer.** With both attacks there are more kinds of gloves, and each needs 3 shops.
- **Accuracy still does not count,** so two pairs that differ only there still share a price.
