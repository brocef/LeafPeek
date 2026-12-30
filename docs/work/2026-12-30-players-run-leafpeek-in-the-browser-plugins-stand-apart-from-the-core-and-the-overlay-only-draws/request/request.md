# Players run LeafPeek in the browser, plugins stand apart from the core, and the overlay only draws

This item holds together the changes that the owner decided on 29 December 2026, for safety and simplicity. It has no code of its own: each part has its own spec, plan and review.

## The decisions

1. **Only the browser.** Players share the game's window with a page in the browser. The core and every plugin run there. The overlay is the one program on their computer, and nobody has to have it. Local development is the only exception, and is not supported as a way to give LeafPeek to players.
2. **Plugins apart from the core.** LeafPeek's own plugins are written in TypeScript with the same public kit that others get, and without special access, except perhaps for the debugging and development plugins. Another developer's plugin can stand in for one of ours on the official site. Plain JavaScript must do.
3. **The overlay only draws.** It takes a fixed, checked description of what to draw, and tells the plugin what was clicked. No plugin's code runs on a player's computer.
4. Signing in stays required on the official site.

## The parts

- Players run LeafPeek only in the browser; the overlay is the one program on their computer
- LeafPeek's own plugins are written with the same kit that other developers get, with its own parts for each plugin
- The overlay only draws what a fixed, checked description says
- Take out browser-share, browser-app and host-process
- Last, after all of these: all of the repository's documentation is reviewed and written anew

"Python leaves main" comes before all of them and belongs to the Rust version's item.

## Not a part

Players loading other people's plugins from files on the official site. It comes after this item, as one of its own (`2026-12-29-players-load-plugins-from-files-on-the-official-site`): it waits for the legal texts and may take weeks or months. What is built here is made so that it can follow.

## Done when

All parts are done, and a player who follows the site's words has nothing of LeafPeek on their computer but the overlay, if they want it.
