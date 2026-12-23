## New

- **LeafPeek has a web site of its own in the making.** On it you sign in with Discord, share the game's window from Chrome or Edge on a computer, see at once whether LeafPeek can read it, and press Start. Then you have the
  Overview, the plugins and the Settings, with nothing installed. Your browser reads the game itself: no picture of it is sent to the site. So far nothing is kept when you reload the page. The site is not open yet;
  who likes to try it runs it on their own computer, as `official-web-app/README.md` says under "Without Docker, for developers".
- For people who build a web app of their own:
  - `App` of `@leafpeek/web` takes `top`, a strip of your own above every page, and `says`, your own sentence in place of the library's about how reading goes.
  - `BrowserReader` of `@leafpeek/web/reader` takes `{ checking: true }`: it reads the game, and no plugin starts before you call `begin()`. `lines()` gives what the reader wrote into its log, and the view's `values`
    hold the map's name.
