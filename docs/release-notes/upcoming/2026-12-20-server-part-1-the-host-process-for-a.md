## New

- For people whose own program drives `leafpeek host-process`:
  - it can say that the last picture is still the same, without sending it again;
  - with `--checking`, LeafPeek first reads the game with no plugin running, and starts the plugins when told to;
  - it can ask for an answer to each message, and each problem says what it is about.

## Changed

- The logs of `leafpeek host-process` no longer tell a player where things are on the computer it runs on, or which system that is. The
  operator still gets all of it on standard error.
- `leafpeek host-process` does not start with a time zone that cannot be used (24 hours or more from UTC). Before, it ran and wrote no logs.

## For plugin authors

- On a server, a plugin's log has names such as `<folder>` and `<plugins>` in place of the folders LeafPeek knows.
