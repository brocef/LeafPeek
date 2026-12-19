## Fixed

- On a Mac, LeafPeek could start on a port that another program, or another LeafPeek, was already using, and the browser could then
  open the wrong one. This happened when one of the two was open to the home network (`--network`). Now LeafPeek does not start, and
  says in one line that the port is in use; start it with `--port` and another number. Stopping LeafPeek and starting it again at
  once still works.

## Changed

- On a Mac, `leafpeek run` and `leafpeek browser-app --network` can no longer run at the same time on the same port, which is 8770
  for both unless you choose another. Give one of them another port with `--port`.
