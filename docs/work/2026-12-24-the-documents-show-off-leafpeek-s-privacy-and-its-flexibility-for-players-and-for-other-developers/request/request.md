# The documents show off LeafPeek's privacy and its flexibility, for players and for other developers

Asked for by the owner in chat on 2026-12-24: update the documentation files, "show off the privacy-forward design of LeafPeek", in particular that the game is read in the player's own browser (Wasm) and not on a server, and "highlight the flexibility of LeafPeek to appeal to other developers who might want to switch over to our project".

## What must hold

- **Every claim is true today and can be looked up:** in the code, in a test, or in the site's privacy notice (`official-web-app/app/privacy/Notice.tsx`). What is built but not merged, or planned, is not told as done.
- **No "the only one", "the first" or "unique".** The owner believed that no other MapleStory tool reads in the browser. A search on 2026-12-24 found several that do, one of them with OpenCV and text recognition compiled to Wasm. Say what LeafPeek does, not what others don't. No other project is named or belittled.
- **Privacy is told whole.** The site does keep something: who the player is at Discord, their sign-ins, the reports that they send, and the logs of its two providers. A sentence such as "nothing leaves your computer" is true of pictures and of what is read, and not of the site as a whole.
- **The official web app stays apart from the library** (`tests/test_official_web_app_apart.py`, and design section 2).
- **Nexon's rules are not explained away:** no promise that a tool is allowed or safe for an account.

## Readers

1. A player who wonders whether to trust it.
2. A developer who has a tool of their own, or wants one, and wonders what LeafPeek would save them.

## References

- `README.md`, `docs/displays.md` ("LeafPeek's reader in a page of your own"), `docs/browser-reader.md`, `docs/plugins.md`, `docs/compatibility.md`, `CONTRIBUTING.md`, `examples/`, `official-web-app/README.md`

## Added 2026-12-24

The owner adds, in their words:

- "I'd also like to add some screenshots to the readme."
- "We should blur/block out usernames."

What must hold for them:

- **Invented data alone,** through the real host and the real pages, and the README says so. No name of a real player is readable: no seller, character, title or chat.
- **Should a picture ever show a real game window,** every name and the chat is covered before it is saved, by a full block and not by a blur, which can be undone. The script and the page on renewing the pictures say so.
- **Nothing of the game's own art,** no private path or address.
- **Three or four pictures,** one near the top and the others where their part is described, each with a line on what it shows and an `alt` text that says the same. At most about 300 KB each, in `docs/` and not in the package.
- **One command makes them again.** They are taken once the Overview's new card "What is read" is in `main`.

**Later the same day,** the owner adds: "The 'Where each part must run' section in the readme is outdated, make sure the agent updates it".

- It knew two ways, everything at home or pictures sent to a web server, and said that no web app is available. The way in which the player's own browser reads was missing.
- The README shows the three ways short: where the engine, the plugins, the web page, the saved data and the overlay are, and what must be on the player's computer in each.
- Of the overlay beside a page that reads in the browser, only what works on `main` today is said.
- The same outdated picture is mended in the other documents. An old decision in the design stays as it was written, and what was decided later is added.
