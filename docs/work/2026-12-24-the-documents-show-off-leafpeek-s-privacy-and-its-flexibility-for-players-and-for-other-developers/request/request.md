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
