# Implement round 1: one rule for recognising the player's own shop

The first implement round; there is no earlier rejection to answer. Nothing is committed yet: the change is in the working
tree.

## What was done, step by step

1. **The function and its test.** The test `test_two_names_are_the_same_once_every_capital_i_is_a_lowercase_l` was added
   to `tests/test_plugins.py` first, with the plan's eleven cases, and run before the function existed: all 11 cases
   failed (`11 failed`), because `same_name` could not be imported. Then `same_name(name, folded)` was added to
   `leafpeek/plugin.py` exactly as the spec's Design gives it, just before `class Plugin`, and `"same_name"` was added to
   the end of `__all__` (capitalised names first, then this one). The test's import was moved to the top of the test file
   with the others. Result: `11 passed`.
2. **The Market Analyzer uses it.** `leafpeek/plugins/market_analyzer/visits.py` imports `same_name` from
   `leafpeek.plugin`; `own()` keeps its name, arguments and return type, returns `same_name(seller, player)`, and its
   docstring now says the seller is compared with the character's name by `leafpeek.plugin.same_name`, None when either
   name is not known.
3. **The Debugger uses it.** `leafpeek/plugins/debugger/main.py` adds `same_name` to its `from leafpeek.plugin import`
   line; the own-shop line is now `mine = same_name(value["seller"], player) is True`; the docstring's last sentence says
   the seller and `player` are compared by `same_name`, the rule the Market Analyzer uses. The scroll-position item had
   not rewritten `player_shop`, so the plan's line numbers held.
4. **Documentation Sync**, as the plan's block lists it:
   - `docs/plugins.md`, "Writing one": a bullet after the `state.values` one, naming `same_name(name, folded)`, what it
     compares, that the built-in plugins use it for the player's own shop, and that it gives None for a missing name.
   - `docs/design.md`, the status bar paragraph (line 586-590): the plugin library's `same_name` does the comparison, so
     every plugin uses one rule.
   - `docs/capabilities/reading/status-bar/description.md`: the plugin library offers the comparison as
     `leafpeek.plugin.same_name`. This is the record `capabilities.yaml` declares as changed; no other capability or
     taxonomy record changes, and the new sentence contradicts no standing record (it adds to the one that already
     offers `character_name_folded` for this comparison).
   - No README, changelog or taxonomy change: the player sees nothing new and no term is added.
5. **Checks**, below.

## Test result (commands run just now)

- `.venv/bin/pytest -q tests/test_debugger.py tests/test_market_analyzer.py tests/test_market_deals.py`: `155 passed`,
  with none of the three files changed.
- `.venv/bin/pytest -q` (the whole suite, foreground): `1695 passed, 4 skipped in 338.38s`.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: `0 errors, 0 warnings, 0 unresolved`, exit 0.
- `grep -rn 'replace("I", "l")' leafpeek/`: one line, `leafpeek/plugin.py:106`.
- `git diff --stat` for this item: `docs/capabilities/reading/status-bar/description.md`, `docs/design.md`,
  `docs/plugins.md`, `leafpeek/plugin.py`, `leafpeek/plugins/debugger/main.py`,
  `leafpeek/plugins/market_analyzer/visits.py`, `tests/test_plugins.py`, plus this round. The working tree also shows
  changes in the item `2026-12-09-reading-files-a-huge-number-in-overlay-json-...`; those are another agent's planning
  work, not this item's.

Acceptance criteria 1-7 are each met by the commands above (criterion 4 by the eleven-case test; criterion 7 by the
`docs/plugins.md` bullet and the capability description).

## What the plan or spec got wrong

Nothing that changed the design. One small inaccuracy: the plan places `same_name` "after the dataclasses and before
`class Plugin`", but `Row`, which sits between the last dataclass (`Button`) and `Plugin`, is a plain class; the function
went after `Row`, directly before `class Plugin`, which is what the plan's "before `class Plugin`" asks for. The plan was
not edited for this.

## Records changed

- `docs/capabilities/reading/status-bar/description.md` (as `capabilities.yaml` declares).
- No taxonomy record.

## Rejections answered

None; this is the first round.
