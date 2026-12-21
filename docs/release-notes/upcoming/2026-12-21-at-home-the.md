## New

- The overlay can now run on the computer with the game while LeafPeek runs on another computer at home. Share the game from
  your browser to LeafPeek as before, then on the game's computer run `leafpeek overlay --app` with the address
  `browser-app` printed, such as `leafpeek overlay --app http://192.168.1.20:8770`. Your plugins are then drawn on the game,
  and the overlay's buttons work as they do with LeafPeek on the same computer; Configure opens the plugins' settings page in
  your browser.
- When the other computer stops answering, the overlay keeps only its small dock, says it is reconnecting and why, and draws
  everything again by itself once LeafPeek answers.
