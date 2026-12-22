## Fixed

- For people who run `leafpeek host-process` for others: a player's logs and notices no longer show the folders LeafPeek knows when they stand
  inside a web address or after a sign written in code. The texts of the plugins' panels no longer show them either.

## For plugin authors

- On a server, the texts of a plugin's panel have names such as `<folder>` and `<plugins>` in place of the folders LeafPeek knows, as its log
  has. This includes the error shown when `draw` fails. On a player's own computer nothing changes.
