# Letter-learning tools share one grouping helper

`leafpeek/tools/description_font.py`'s `_words` and `_groupings` are modified copies of `leafpeek/tools/minimap_font.py`'s
(`_words` and `_groupings`, about lines 75-108 there). A fix to one, such as the touching-pair rules the minimap item added,
does not reach the other. Make one shared helper both tools use, with each tool's own rules as options (pairs for the
minimap's titles; spacing per letter for the bold letters).

## Origin

The Mac session's adversarial code review of the bold-letters item, 2026-12-13, which listed it under "file as separate items".

## References

- leafpeek/tools/minimap_font.py and leafpeek/tools/description_font.py: the two copies.
