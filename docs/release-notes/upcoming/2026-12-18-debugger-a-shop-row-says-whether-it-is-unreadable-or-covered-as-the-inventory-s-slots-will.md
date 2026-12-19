## Changed

- For a shop row that LeafPeek could not read, the Debugger now says "covered" when the mouse, a description or another window lies over it,
  and "unreadable" when the row is in plain view. It says "unreadable or covered" only when it cannot tell.

## For plugin authors

- The values `shop` and `player_shop` have a new field, `covered`, which says this for each row that is `None` (docs/plugins.md). The rows
  themselves are as before.
