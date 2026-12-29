# Players load plugins from files on the official site

A player can load a plugin from a file on the official site, also in the place of one of LeafPeek's own, and go back at any time.

This is step 8 of the parent item. The spec there says how it works, in sections 1, 2, 4 and 8. The library has everything after step 7 of the parent's plan. This item switches it on.

## What is wanted

- The button and the pages of the library, switched on for the site.
- The site's own texts: what a plugin from a file can and cannot do, in its Terms and Privacy Policy.
- "Delete my data" takes the plugins from files with it, code, settings and data.
- The record `official-web-app/plugin-pages`.

## What it waits for

- **Step 7c of the parent's plan,** and the overlay that shows whose a drawing is (step 4b of the overlay's item).
- **The texts** of the Terms and the Privacy Policy.
- **The owner,** for two things: a word before it is switched on, and the answer whether a loaded plugin may see other players' names if the player allows it. The switch for that stands at "no" until then.

## What proves it

- The tests of the parent's criteria 1, 12, 13, 17 and 19 on the site itself, with a signed-in player.
- Firefox and WebKit, by hand, with the result in `docs/compatibility.md`.
