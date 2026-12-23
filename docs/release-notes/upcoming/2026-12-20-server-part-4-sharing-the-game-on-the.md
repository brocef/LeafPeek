## New

- LeafPeek is getting a web site of its own, where nothing has to be installed. You sign in with Discord, share the game's window in Chrome or Edge on a computer, see what LeafPeek reads in it, and press
  Start. Then you have the same pages as in LeafPeek itself. Your browser reads the game: no picture of it is sent to the site. The site is not open yet; developers can run it on their own computer, as
  `official-web-app/README.md` says. So far nothing is kept when you close or reload the page.
- For developers of web apps that use `@leafpeek/web`:
  - `App` takes `top`, for buttons of your own above every page, and `says`, for a sentence of your own about the connection.
  - LeafPeek's reader in a page can first check whether the game is read, and starts the plugins when told to (`checking` and `begin()`). It also gives its log (`lines()`).
  - The view's `values` hold the name of the map, as `map`.
