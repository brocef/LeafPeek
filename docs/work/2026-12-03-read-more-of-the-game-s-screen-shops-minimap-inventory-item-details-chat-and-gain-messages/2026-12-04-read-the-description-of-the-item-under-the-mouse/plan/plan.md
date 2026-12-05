# Plan: read the description of the item under the mouse

1. **Letters.** `tools/build_letters.py` also draws Arial Bold at 12 and 14 pixels, solid pixels only. Done when all 112 recorded names are read.
2. **The reader.** `leafpeek/builtin/descriptions.py`: finds the dots, then reads the name, requirements, jobs and stats. The requirements' digits come from the recording. Riskiest: the stat lines, which mix two fonts and four colours.
3. **Into the engine**, with the speed checked on black, white and recorded pictures.
4. **Tests.** Descriptions written down by eye, made pictures for covered and unknown parts, and every other recording sampled.
5. **More names.** `tools/learn_pictures.py` also learns from descriptions: the item's slot is under the mouse, so the names are matched by eye from the list it prints.
6. **Examples, documents and records.** `examples/descriptions.py`, README, `docs/design.md` (6.5), `docs/items.md`, and the capability.

## Documentation Sync

The project declares no documentation entries. Step 6 is the documentation work.

## Verification

`.venv/bin/pytest`, `check-rules` and `tcw validate`. Items that were never recorded need the QA plan, with the game open.
