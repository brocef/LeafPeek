Found by the review of the tables refresh (2026-12-14). OSMS's maps.json of 2026-12-09 adds two maps whose names use a
curly apostrophe (U+2019): 80004600 "Zelya’s Home" and 80004700 "Road’s End". No earlier map had one. The minimap's
letters (`leafpeek/builtin/templates/minimap.json`) have only the straight `'`, so the minimap reader can give
"Zelya's Home" but never the table's spelling, and `maps.titled` finds no map. `tests/test_minimap.py` skips titles it
cannot draw, so no test fails. Five item names already have the same character (Zelya’s statues and others).
Not yet known: whether the game draws ’ differently from '. Needs a capture of the minimap in one of these maps
(a collection task) before deciding, for example, to compare titles with the two apostrophes treated as one.
