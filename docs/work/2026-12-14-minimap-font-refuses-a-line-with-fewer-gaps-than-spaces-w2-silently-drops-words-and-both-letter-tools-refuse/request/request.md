# minimap-font refuses a line with fewer gaps than spaces, and both letter tools refuse an empty word with a message

Found while comparing the two copies of `_words` for
`leafpeek.work/2026-12-13-letter-learning-tools-share-one-grouping-helper-description-font-s-words-and-groupings-are-modified-copies`
(its spec calls these W2 and the "two spaces in a row" edge case).

1. **W2.** `leafpeek/tools/minimap_font.py` `_words` does not refuse a line whose ink has fewer gaps than the text has
   spaces. It cuts the line at every gap it has and returns fewer words than the text; `learn` then pairs words with
   pieces by `zip`, so the words left over are silently dropped. For example "a b" over a single piece gives one word and
   "b" is never learned or checked. `description_font._words` refuses such a line. No title in the maps table reaches this
   through the command today (it needs a title with no more letters than twice its words less one), but `learn` and
   `_words` can be called with one. minimap-font should refuse the line, as description-font does.
2. **An empty word.** A text with two spaces in a row (or a leading or trailing space) gives an empty word. Both tools
   should refuse such a text with a plain message saying which text has the empty word, instead of failing with a
   traceback or quietly doing something odd. Check what each tool does today first, and add a test for each.
