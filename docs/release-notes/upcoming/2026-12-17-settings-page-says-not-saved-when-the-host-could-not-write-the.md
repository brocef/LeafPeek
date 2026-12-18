## Fixed

- On the web page's Settings, a value that LeafPeek could not write to its settings file now says "Not saved; see the notices."
  It used to say "Saved", though the value was lost when LeafPeek ended.

## For plugin authors

- The view that displays read has a new key, `unsaved`: the settings whose values LeafPeek uses but could not write to their file
  (docs/displays.md).
