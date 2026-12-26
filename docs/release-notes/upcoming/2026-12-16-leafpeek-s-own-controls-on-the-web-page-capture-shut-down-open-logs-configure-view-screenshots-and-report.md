## New

- The web page has a Controls page. From it you can save the picture of the game (Capture), at once or after a wait of up to 30 seconds,
  open the folder with your captures, open LeafPeek's log, go to the issues page, and shut LeafPeek down. Shut down asks first.
- Under Settings on the web page, each form opens its settings file and its log.
- The page now says when LeafPeek is shutting down and when it was shut down, and names the command that starts it again.

A page opened from another computer at home (`leafpeek browser-app --network`) can only go to the issues page: the rest works only on the
computer that runs LeafPeek.

## For plugin authors

- LeafPeek's own page adds a key, `controls`, to the view it gives its pages. `Host.view()` does not have it, and a program that shows
  plugins itself has nothing to change (docs/displays.md, "LeafPeek's own controls").
