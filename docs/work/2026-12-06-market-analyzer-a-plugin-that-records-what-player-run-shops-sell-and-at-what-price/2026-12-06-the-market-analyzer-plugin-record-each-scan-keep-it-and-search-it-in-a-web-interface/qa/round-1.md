---
verdict: accepted
judges: 3
---

# QA, round 1

Run by the implementing agent on the Mac, 2026-12-08, in the Claude browser, with made-up scans only (400 visits of
made-up sellers, written by the scratchpad script `ma/fill.py`).

- **Scenario 2, `leafpeek browser-app`'s page: passed.** `LEAFPEEK_DATA=<scratch> leafpeek browser-app --port 8772`
  with the made-up store in `<scratch>/browser-app/plugin-data/market_analyzer/`. The page showed the Market Analyzer
  with the newest listings (when, item, price each, stock or SOLD, seller with channel and map). Typing "Blue Potion"
  and Enter showed its six numbers (usual 247, "sold, last 1 day"), the price chart with listed, sold and the usual
  line, the 24-hour view when chosen, and current listings cheapest first with "-30%" and so on. Earlier, through the
  same page server: a part of a name ("ore") offered "Steel Ore", which opened it.
- **Scenario 1, `leafpeek run --page`: not run**, since `leafpeek run` needs the game open. It does not matter for
  the verdict: `--page` calls the same `serve` that scenario 2 used (`leafpeek run --help` lists it), and the page
  and plugin are the same.
- **Scenario 3, cheaper than usual on the game: not run**, as the QA plan says: it needs the player-shop reader. The
  boxes and "-23%" are checked by `test_a_row_cheaper_than_usual_is_marked_on_the_game_and_others_are_not`, and the
  scenario moves to the reader part's QA.

Nothing is recorded from the game until the player-shop reader exists; the capability's Gaps say so.
