## Fixed

- A plugin's panel no longer lags behind when the computer is busy or the plugin answers quickly: LeafPeek reads what a
  plugin writes as soon as it arrives, instead of pausing after each line, so a new answer no longer waits behind old ones.

## For plugin authors

- When a plugin sends several drawings quickly, LeafPeek checks and shows only the newest; the older ones are dropped
  unchecked. LeafPeek checks at most two of a plugin's drawings each time it steps.
