# Implement round 1

Branch `clean-price`, worktree `.claude/worktrees/clean-price`. The Market Analyzer and `leafpeek price` give no cost to make for
equipment whose name several of the game's items share, and say why. Nothing changed in `leafpeek/platform/`, the dependencies or
what the store keeps.

## What was done

- **The question:** `several(name)` in `leafpeek/tables/items.py`, whether more than one game ID has the name, in any category. An
  item entered twice with one ID is one item.
- **The rule:** `judge` in the Market Analyzer's `verdict.py` asks it before the first price is looked up and before any cost is
  worked out. It answers with the existing `CannotMake` and the reason "can't be priced, since several items share its name". The
  overlay, the panel and the command show that reason with no change of their own.
- **Unchanged:** a clean item of a shared name still says nothing, and Blue Moon without `--id` still lists its IDs.

## Tests

- **Before the code,** 23 cases failed. Some failed only because the new names did not exist yet, so the finished rule was also
  broken on purpose, one way at a time:
  - never applied: 22 failed, among them all 18 names;
  - entries counted instead of IDs: the 2 tests for an item listed twice failed;
  - asked after the prices were looked up: all 18 names failed.
- **Now:** 588 passed, 0 failed, in one process: the Market Analyzer, deals, scroll overlay, hover, verdict, cost, price command,
  game tables (with the equipment), items and both player shop files. The full suite was not run; the orchestrator runs it.
- `check-rules leafpeek/` exits 0. `tcw validate` reports 0 errors and 0 warnings.
- Two existing tests changed with the rule, as the spec says.

## Records and documents

- The gaps of `plugins/market-analyzer` and `tools/price`.
- `docs/design.md` (the Market Analyzer's verdict), `docs/plugins.md` (beside `leafpeek price`) and a release note.
- The spec has the decision at its top, and criteria 7 and 8 from the orchestrator's answer.

## What the plan or spec got wrong

Nothing that changed the design. The spec did not name `docs/plugins.md`; the plan added it.

## Autonomous decisions

Decided by the orchestrator on 2026-12-19:

- **Rule a:** no figure for a shared name. A wrong price shown as certain is worse than none.
- **All 18 names,** the 11 male and female pairs and Hero's Gladius included. Nothing recorded shows that a pair's versions cost the
  same. The cost is that those names lose a figure that may have been nearly right.
- **Not taken:** telling the listings apart by the row's picture (b), and leaving it to the item that records hovered listings (c).

## Text for a new item

Title: Market Analyzer: the usual price and the web page mix the items of a shared name, and a Hero's Gladius row can get a percent
label

> Found while planning
> `2026-12-14-market-analyzer-the-clean-price-mixes-listings-of-different-items-that-share-one-name`, which stopped the cost to make
> for shared names only.
>
> 1. **The usual price and the web page.** `prices.usual` and the page's `prices.item` take every listing and sale of a name, whichever
>    item it is, and do not say so. The table has 115 names that several items share. 60 are read as equipment and get no percent label
>    on the overlay. The rows of the other 55 can get one. Some are harmless: Gloves Attack Scroll: Lesser has two IDs with one effect.
>    The others (Red Potion, Blue Potion, Elixir, Old Ring and so on) were not checked: find out which are really different items that
>    players can sell.
> 2. **A Hero's Gladius row.** The name is both a weapon and an Etc item, so the shop reader gives the row no category
>    (`player_shop._row`). The Market Analyzer leaves out labels only for the category "Equip" (`Analyzer._label`), so this row can get
>    a percent label, which equipment must not have, since its price depends on its stats. Four Cash Shop names shared with an Etc or
>    Setup item are in the same position.
>
> Not seen yet in the recorded listings as a wrong label; found by reading the code and the tables.

## Not checked

- In the game. No recorded shop list has a clean price for one of these names.
- Whether the Etc item Hero's Gladius can be sold in a player shop.
