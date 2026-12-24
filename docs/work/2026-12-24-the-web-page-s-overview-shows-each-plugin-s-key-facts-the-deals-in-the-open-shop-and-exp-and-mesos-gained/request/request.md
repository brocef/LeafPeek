# The web page's Overview shows each plugin's key facts: the deals in the open shop, and EXP and mesos gained and per hour

Asked for by the owner in chat on 2026-12-24, in their words: "the dashboard for the web UI should have a better readout for the plugin information. In particular, the progression tracker should show a bit more information. For example, it should show what the good and bad deals are in the current shop, rather than just the number. The progression tracker should show key stats like xp and mesos gained, xp/hr and mesos/hr."

- **Market Analyzer's card:** which items of the open shop are good and bad deals, not only how many. (The owner's text names the progression tracker for this too; the deals are the Market Analyzer's, so it is taken as meant for that card.)
- **Progression Tracker's card:** EXP gained, EXP per hour, mesos gained, mesos per hour.
- **In general:** a card says what matters about its plugin at a glance.

## Why it is as it is

A card draws the first stat or section of the plugin's overlay panel, else its first three parts (`preview` in `web/library/src/pages/Overview.tsx`). The Progression Tracker's first three are its buttons, the session's time and the EXP gained; the rest comes after them and is left out. The Market Analyzer's panel gives only the number of deals.

## Origin

Chat, after two pictures of the page with made-up data.

## References

- `leafpeek/plugins/progression_tracker/main.py`, `rows`: all four numbers are worked out there already
- `leafpeek/plugins/market_analyzer/page.py`: the open shop's table, with each row's deal
- `2026-12-23-leafpeek-says-what-it-is-reading-now-…`: changes the same page (the card "What is read", and rows marked with `Explains`), and is merged first
- `2026-12-15-a-folded-card-shows-a-short-summary-beside-its-title`: a short summary on the overlay, which is another place

No blockers beyond that merge.
