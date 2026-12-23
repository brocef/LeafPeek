# Spec: a button "Open web UI" in the settings window

## What the player gets

At the right end of the settings window's line "LeafPeek" stands **Open web UI**. A click opens LeafPeek's web page in the player's browser.
The window keeps its size, and every other button its place.

## Decisions

- **Where the page is not on this computer, there is no button.** `leafpeek overlay` draws for a core that runs elsewhere and does not know the
  page's address. With `leafpeek run --overlay` the page is always there: a port that is taken stops LeafPeek before anything starts.
- **The address** is the one LeafPeek prints, from one function for both, so `--port` is followed. It holds no key.
- **No new way to open things.** It goes through `leafpeek.desktop`, as Report issue does, so nothing under `leafpeek/platform/` changes. A browser that
  cannot be started is told in the window, as for the other buttons.
- The click is on LeafPeek's own window. Nothing is sent to the game.

## Acceptance criteria

1. With an address: the button is there, inside the window, at scale 1 and 2; the window's height and the other buttons' places are as without it. It lies on no other button.
2. Without an address, as in `leafpeek overlay`: no such button.
3. A click opens exactly the address of the page, once, and sends the host nothing.
4. `leafpeek run --overlay --port N` opens port N.

## QA

With `leafpeek run --overlay`: Settings, then Open web UI. The page opens in the browser, and the game goes on as before.
