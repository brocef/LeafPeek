## New

- The game can be shared on one computer and read on another on the same home network. `leafpeek browser-share --network`
  with the reading computer's address lets that computer read the shared pictures; `leafpeek browser-app --share
  <address> --network` on the reading computer reads them, and lets the game's computer open the plugins' page. Only the
  computers named can connect, with no password, for that run only, and the share's page still opens only on the game's
  computer. docs/displays.md, "From another computer on the home network", says how, and what Windows and macOS may ask.

## Changed

- `leafpeek browser-app` now says why it cannot read the share (for example, that nothing answers on that port), once for
  each new reason, and says when it reads it again. Before, it waited without a word.
