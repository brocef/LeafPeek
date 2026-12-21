# Implement round 1

Branch `shared-names`, worktree `.claude/worktrees/shared-names`, on top of `clean-price`. Neither `clean-price` nor origin/main had
moved, so nothing was merged. Nothing changed in `leafpeek/platform/`, the dependencies, the table files, what the store keeps, or
`web/` at the repository's top.

## What was done

- **What the tables show of a name:** `shared(name)` in `leafpeek/tables/equipment.py` answers one item, different items or not known,
  and nothing for a name with one ID. `leafpeek/tables/items.py` gained `all_named(name)`, and an item's record keeps every ID's
  sub-category.
- **The label:** `Analyzer._label` gives none when the answer is different items: 12 names today.
- **The web page:** `prices.item` gives `several_items`, true for the 105 shared names not shown to be one item. The plugin's page then
  shows the spec's sentence under the usual price. The numbers, the history and "vs usual" are as before.

## Tests

- **Before the code,** 18 of the 22 new cases failed: the 12 names, the drawn Hero's Gladius row in both font sets, the two about the
  tables, and the page's data and sentence. The other 4 check labels that must stay.
- **The rule broken on purpose:**
  - no name left out: 14 failed (the 12 names, and the Hero's Gladius row in both font sets);
  - every shared name left out: 4 failed (the 43 other names, the Red Potion row in both font sets, and the scroll overlay's test with
    a Red Potion row).
- **The page itself,** run with jsdom outside the repository: the sentence shows for Red Potion and Leaf, and not for Opal and Gloves
  Attack Scroll: Lesser, with no script error. The test in the repository checks only the page's text.
- **Now:** 1095 passed, 46 skipped, 0 failed, in one process: the Market Analyzer, deals, scroll overlay, hover, verdict, scrolling,
  price command, game tables (with the equipment), tables, items, tier icons, gain messages, player shop and its capital I, shortened
  shop names, and the web page. The 46 are tier-icon tests whose recordings are not on this computer.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings. The full suite was not run; the orchestrator runs it.

## Records and documents

- The gaps of `plugins/market-analyzer`.
- `docs/design.md`, `docs/plugins.md`, the Market Analyzer's part of `README.md`, and a release note.

## What the plan or spec got wrong

- The first spec proposed rule a. It was corrected for the decision below before any code was written.
- The first spec said that `test_the_other_rows_labels_are_unchanged` had to change. Under rule b it does not, and it was not touched.

## Autonomous decisions

Decided by the orchestrator on 2026-12-19:

- **Rule b:** no label only when the tables show that a name's IDs are different items. The 33 names of which nothing is known keep
  theirs: a buyer sees the same thing in every shop, and losing the label is noticed today, against a fault nobody has seen.
- **Not taken:** rule a (a label only where a table shows one item), which would also take it from Red Potion, Blue Potion and Elixir.
- **The web page's sentence** for all 105 names, with the history, the numbers and "vs usual" kept.

Decided while building:

- A name of which only some IDs are equipment scrolls counts as different items. No name is like that today.

## Text for a new item

Title: Item tables: find out whether the 33 names with several IDs of one kind are one item each

> The Market Analyzer shows a percent beside a shop row unless the tables show that its name belongs to different items
> (`equipment.shared`). For 33 names, Red Potion, Blue Potion, Elixir and Maple Leaf among them, the tables hold only the same name,
> category and sub-category for every ID, so the answer is "not known" and the percent stays. It is wrong if the IDs are different items.
>
> `leafpeek tables update` already reads OSMS's items.json, whose records have a price and stats for every item. Look at whether those
> fields agree for the IDs of each of the 33 names. If they tell the IDs apart, keep in the table whether a name's IDs agree, and let
> `equipment.shared` use it. The names shown to differ then lose the percent, and the web page stops saying of the others that their
> prices can be of different items.
>
> It needs a fetch from the network by a developer. The 33 names are in the spec of
> `2026-12-19-market-analyzer-the-usual-price-its-percent-label-and-the-web-page-mix-the-items-of-a-shared-name`.

## Not checked

- In the game. No recorded shop sold one of the 12 names.
- The QA plan is not posted as a comment, since this run's rules leave comments to the orchestrator.
