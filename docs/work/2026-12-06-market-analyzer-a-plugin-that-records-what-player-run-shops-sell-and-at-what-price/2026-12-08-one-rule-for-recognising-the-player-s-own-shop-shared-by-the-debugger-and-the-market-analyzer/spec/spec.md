# Spec: one rule for recognising the player's own shop, shared by the Debugger and the Market Analyzer

## Capability changes

No change for the player: both plugins mark the same shops as the player's own as they do today.

For developers, one capability changes: `leafpeek.capabilities/reading/status-bar`. Its description says a developer can
get the name with every capital I written as a lowercase l "to compare it with other names written the same way"; after
this change the plugin library also offers the comparison itself, `same_name` in `leafpeek.plugin`, so a plugin compares
names the way the built-in plugins do instead of writing the rule again.

No taxonomy terms are added, changed or removed.

## Problem

A capital I and a lowercase l have the same pixels in the status bar's font, so the status bar offers the character's name
as `character_name_folded`, with every capital I written as a lowercase l (`leafpeek/builtin/status_bar.py:224-239`,
`FoldedName`; its font has no capital I, `_names_folded`, line 139). A shop's seller is read with the two letters told
apart, so to tell whether a shop is the player's own a plugin folds the seller the same way and compares.

That rule is written twice:

- `leafpeek/plugins/debugger/main.py:78`, in `player_shop`:
  `mine = bool(value["seller"] and player and value["seller"].replace("I", "l") == player)`
- `leafpeek/plugins/market_analyzer/visits.py:61-65`, `own(seller, player)`:
  `return None if not seller or not player else seller.replace("I", "l") == player`, used by `Visit.own`
  (`visits.py:158-162`, which decides which visits are cut into parts while open, through `own_shop`, line 133) and by the
  overlay's "Your shop" line (`leafpeek/plugins/market_analyzer/main.py:177`).

The Debugger's docstring (`debugger/main.py:74-76`) says it compares "as the Market Analyzer does", and its test
(`tests/test_debugger.py:76-82`) is the owner's way of checking what the Market Analyzer will treat as their shop. If one
copy changes and the other does not, the Debugger stops showing what the Market Analyzer does, and nothing fails.

The capital-I folding exists because of the item that added the own-shop rule
(`2026-12-08-read-the-player-s-own-shop-too-and-mark-it-as-theirs-in-the-market-analyzer`): `character_name` is never
read for a name with either letter, so the folded name is the only name such a player has.

### Where the one copy can live

Plugins are programs of their own (`docs/plugins.md`, "Writing one"), started with the Python LeafPeek runs with, so they
can import from the `leafpeek` package; the plugin library, `leafpeek/plugin.py`, is the documented part of it, and all
three built-in plugins import from it (`debugger/main.py:11`, `market_analyzer/main.py:25`,
`progression_tracker/main.py:12`). The places considered:

- **`leafpeek/plugin.py` (chosen).** The documented library every plugin already imports; it imports only the standard
  library and `leafpeek.overlay`. `character_name_folded` is offered "for plugins" (`status_bar.py:303`), so the rule for
  using it belongs with what plugins are given, and a third-party plugin gets it too.
- `leafpeek/builtin/status_bar.py`, beside `FoldedName`: that module is part of the core's reading; importing it loads
  OpenCV, NumPy and the glyph engine (`status_bar.py:12-16`) into every plugin program that uses the rule.
- `leafpeek/helpers/`: these are the engine's analyses of events (`leafpeek/helpers/__init__.py`, the `Helper` class),
  run inside the core, not functions for plugins.
- A module inside one plugin, imported by the other: makes the Debugger depend on the Market Analyzer's files.

## Goals

1. One function, `same_name(name, folded)`, in `leafpeek/plugin.py`, is the only place the rule is written.
2. The Debugger's own-shop check and the Market Analyzer's `own()` both use it, and decide exactly as today for every
   value either can be given.
3. One test of the rule; every existing Debugger and Market Analyzer test passes unchanged.
4. `docs/plugins.md` tells plugin writers the function exists.

## Non-goals

- **Fixing a visit's ownership once it is first decided** (the first point in the comment of 2026-12-09). Decided: no
  change, for these reasons. The character's name only changes with the character, and the core then forgets it
  (`market_analyzer/main.py:48-53`), while `Visits.see` keeps the last name it had (`visit.player =
  context.get("character") or visit.player`, `visits.py:208`), so the name forgotten never unmarks a visit. A different
  name can reach a marked visit only if another character is logged in and looks at the same shop within `JOIN` (60
  seconds, `visits.py:20`) of the visit's end, so that the ended visit is continued. That character is then not the
  shop's owner, and the visit gathering rows from single pictures again is what any other player's shop does. Making the
  mark stick would also touch `Visits.see`, which this item otherwise leaves alone.
- **A look at the player's own shop lasting one picture lists nothing** (the second point). That follows from the rule,
  set by the open-shop item, that a row of the player's own shop joins only once two pictures in a row show it alike
  (`visits.py:212-225`); it is not about how the shop is recognised, and changing it belongs to that rule's own item.
- Changing how either plugin shows or stores the mark, the `own` column, or the colour.
- Changing `FoldedName` or `character_name_folded`.
- Anything about the player-shop reader's scroll position (a separate item planned at the same time).

## Design

In `leafpeek/plugin.py`, added to `__all__`:

```python
def same_name(name: str | None, folded: str | None) -> bool | None:
    """Whether two names are the same once every capital I in each is written as a lowercase l, since the status bar's
    font gives the two letters the same pixels. `folded` is usually `character_name_folded`; `name` another name read with
    the letters told apart, such as a player shop's seller. None when either is missing or empty."""
    if not name or not folded:
        return None
    return name.replace("I", "l") == folded.replace("I", "l")
```

Folding `folded` too makes the function give the same answer whichever argument was folded first; for every real
`character_name_folded` it changes nothing, since that value never holds a capital I (its font has none,
`status_bar.py:139-140`). So for every pair the two current copies are given, the answer is the same as today:

- Market Analyzer: `own()` in `visits.py` keeps its name, its arguments and its docstring's meaning, and returns
  `same_name(seller, player)`. `main.py:29` and `main.py:177` keep importing and calling `own` unchanged.
- Debugger: `mine = same_name(value["seller"], player) is True`, which is `False` where the old expression was `False`
  and where it was falsy for a missing name (the old `bool(...)` of an empty seller or player).

The Market Analyzer's `own()` stays as a thin wrapper so that the file the scroll-position work may change
(`market_analyzer/main.py`) is not touched by this item.

## Acceptance criteria

1. `grep -rn 'replace("I", "l")' leafpeek/` prints exactly one line, in `leafpeek/plugin.py`.
2. `leafpeek/plugin.py` defines `same_name` and lists it in `__all__`.
3. `leafpeek/plugins/debugger/main.py` and `leafpeek/plugins/market_analyzer/visits.py` each import `same_name` from
   `leafpeek.plugin` and call it for the own-shop decision.
4. One new test in `tests/test_plugins.py`, parametrised, checks `same_name` on at least: equal names (`True`); different
   names (`False`); a seller with capital I against the folded name (`"SeIIer"`, `"Seller"` → `True`); a seller with a
   lowercase l against a folded name that differs elsewhere (`False`); either argument `None` or `""` (`None`); and the
   arguments the other way round (`"Seller"`, `"SeIIer"` → `True`).
5. `.venv/bin/pytest tests/test_debugger.py tests/test_market_analyzer.py tests/test_market_deals.py` passes with no test
   in those files changed (`git diff --stat` shows none of the three).
6. `.venv/bin/pytest` passes, `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate` is clean.
7. `docs/plugins.md` names `same_name` and what it is for, in the "Writing one" list; the status-bar capability's
   description says the plugin library offers the comparison.

## Risks

- **A plugin written against this function needs a LeafPeek that has it.** Only the built-in plugins use it now, and they
  ship with LeafPeek, so they always have it.
- **The Debugger's answer for a missing name.** The old expression gave `False` for an empty or missing seller or player;
  `same_name(...) is True` gives `False` for those too. The existing parametrised test covers a missing player
  (`tests/test_debugger.py:71`); a missing seller is covered by criterion 4's `None` cases plus the `is True`.
- **Two items changing the Debugger's `player_shop` at once.** The scroll-position item may change its first line (the
  part of the list shown); this item changes only the `mine` line, its docstring and the import line, so the two merge
  without overlapping lines unless that item rewrites the whole function.
