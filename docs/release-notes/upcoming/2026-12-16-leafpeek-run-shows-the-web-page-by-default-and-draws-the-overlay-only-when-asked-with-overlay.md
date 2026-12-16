## Changed

- `leafpeek run` now shows the plugins on a web page at http://127.0.0.1:8770, and draws nothing on the game. Open the address
  it prints in a browser on the same computer: each plugin's panel is there, with its buttons and a box to turn it on or off.
- To draw on the game as before, with the Settings and Hide buttons, start `leafpeek run --overlay`. The web page is there too.
- `--port` picks another port for the page. If another LeafPeek, or another program serving on 127.0.0.1, already uses the
  port, or the number is not a port (0 to 65535), LeafPeek says so in one line and does not start.
- `--page` is no longer needed. It is still accepted and changes nothing.
