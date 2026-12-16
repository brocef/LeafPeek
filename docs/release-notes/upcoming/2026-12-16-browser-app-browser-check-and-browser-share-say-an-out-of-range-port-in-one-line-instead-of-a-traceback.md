## Fixed

- `leafpeek browser-app`, `browser-check` and `browser-share` now say in one line when they cannot use the port they were
  given, either a number that cannot be a port or a port another program already uses, and start nothing, instead of
  printing a long error. On Windows, `browser-check` and `browser-share` no longer start quietly on a port another program
  already uses. No LeafPeek command suggests a port number above 65535 any more.
