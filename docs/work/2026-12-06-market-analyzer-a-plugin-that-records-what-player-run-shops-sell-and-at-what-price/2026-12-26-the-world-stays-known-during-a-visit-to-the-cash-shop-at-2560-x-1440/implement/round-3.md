# Implement round 3

After two code reviews of bdc5c314; commit a9605b5d on `world-in-cash-shop`. No rule changed.

- **A known limit is named:** a share that stalls after the visit on a picture of the status bar keeps the world, as it does without a visit. The records had said that the rule opens no way to a wrong world. Design 7.4, the spec and a test say it now.
- **`tools/measure_cash_shop.py`** marks the picture at which `--world` filled the world in, and never fills it in after a world was known. It could hide a lost world before. The Windows results are not touched: the world was known in every picture of the visit.
- **The shortest dark time** of a change of channel is 1.32 seconds, measured on Windows, and not 1.52. The limit of 1.25 holds.
- **Tests:** the five near files, 562 passed and 36 skipped, run just now; `check-rules` and `tcw validate` pass.

What the spec got wrong: goal 3, as said above.
