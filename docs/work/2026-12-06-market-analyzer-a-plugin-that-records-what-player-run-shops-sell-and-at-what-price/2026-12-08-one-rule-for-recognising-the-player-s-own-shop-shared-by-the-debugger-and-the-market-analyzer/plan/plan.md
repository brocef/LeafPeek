# Plan: one rule for recognising the player's own shop

Spec: `../spec/spec.md`. Each step leaves `.venv/bin/pytest` passing.

## Files this item changes, and only these

- `leafpeek/plugin.py`
- `tests/test_plugins.py`
- `leafpeek/plugins/market_analyzer/visits.py` (only the body and docstring of `own()`, lines 61-65, and the import lines)
- `leafpeek/plugins/debugger/main.py` (only the import line 11, the `player_shop` docstring, lines 74-76, and the `mine`
  line, 78)
- `docs/plugins.md`
- `docs/design.md` (one sentence in the status bar's paragraph, around line 588)
- `docs/capabilities/reading/status-bar/description.md`

It does not touch `leafpeek/builtin/player_shop.py`, `leafpeek/plugins/market_analyzer/main.py`, or any existing test in
`tests/test_debugger.py`, `tests/test_market_analyzer.py` or `tests/test_market_deals.py`, so it can be built beside the
scroll-position item. If that item has rewritten the Debugger's whole `player_shop` function by the time this one is
built, apply step 3 to the new function's own-shop line instead.

## Steps

1. **The function and its test.** In `leafpeek/plugin.py`, add `same_name(name, folded)` exactly as the spec's Design
   gives it, after the dataclasses and before `class Plugin`, and add `"same_name"` to `__all__` (keeping it sorted as
   it is now: capitalised names first, then this one). In `tests/test_plugins.py`, add one parametrised test,
   `test_two_names_are_the_same_once_every_capital_i_is_a_lowercase_l`, importing `same_name` from `leafpeek.plugin`,
   with these cases (name, folded, expected):
   `("Seller", "Seller", True)`, `("Seller", "Someone Else", False)`, `("SeIIer", "Seller", True)`,
   `("Seller", "SeIIer", True)`, `("IvoIl", "lvoll", True)`, `("Ivy", "lvoll", False)`, `("Sel", "Seller", False)`,
   `(None, "Seller", None)`, `("", "Seller", None)`, `("Seller", None, None)`, `("Seller", "", None)`.
   Done when: the new test passes and `.venv/bin/pytest` passes.

2. **The Market Analyzer uses it.** In `leafpeek/plugins/market_analyzer/visits.py`, import `same_name` from
   `leafpeek.plugin` and make `own()` return `same_name(seller, player)`. Keep the function's name, arguments and return
   type; shorten its docstring to say it is the player's own shop when the seller is the character's name, compared by
   `leafpeek.plugin.same_name`, and None when either name is not known.
   Done when: `.venv/bin/pytest tests/test_market_analyzer.py tests/test_market_deals.py` passes with those files
   unchanged.

3. **The Debugger uses it.** In `leafpeek/plugins/debugger/main.py`, add `same_name` to the `from leafpeek.plugin import`
   line, replace line 78 with `mine = same_name(value["seller"], player) is True`, and change the docstring's last
   sentence to say the seller and `player` are compared by `same_name`, the rule the Market Analyzer uses.
   Done when: `.venv/bin/pytest tests/test_debugger.py` passes with that file unchanged, and
   `grep -rn 'replace("I", "l")' leafpeek/` prints only the line in `leafpeek/plugin.py`.

4. **Documentation Sync** (one block, below).

5. **Checks.** `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0), `tcw validate` (clean), and
   `git diff --stat` lists only the files named above.

## Documentation Sync

The project declares no `work.documentation` entries (`tcw work docs`), and `AGENTS.md`/`CLAUDE.md` have no Documentation
Sync section; their standing rules are that `docs/design.md` is kept up to date when a decision changes, and that the
capabilities ledger is kept up to date with each change. The triggers that fire:

- `docs/plugins.md`, "Writing one": add a bullet after the one about `state.values`: `same_name(name, folded)` tells
  whether a name read with capital I and lowercase l told apart (a player shop's seller) is the same as
  `character_name_folded`, the way the built-in plugins tell the player's own shop.
- `docs/design.md`, status bar paragraph (around line 588): after "for plugins that compare the name with another written
  the same way (the Market Analyzer's own shop)", add that the plugin library's `same_name` does the comparison.
- `docs/capabilities/reading/status-bar/description.md`: add that the plugin library offers the comparison
  (`leafpeek.plugin.same_name`). This is the record `capabilities.yaml` declares as changed.
- No README, changelog or taxonomy entry changes: the player sees nothing new, and no term is added.

## Verification

- Acceptance criteria 1-7 are all checked by commands in steps 1-5.
- That both plugins still decide the same shops as before in the running game cannot be checked by the tests beyond the
  existing ones; the QA plan's scenarios cover it with the game open.
