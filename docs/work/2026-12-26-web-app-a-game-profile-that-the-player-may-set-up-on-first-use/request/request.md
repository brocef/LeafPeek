# Web app: a game profile that the player may set up on first use

**A stretch goal** (the owner, 26 December 2026). It stays at the request stage for now.

## What and why

The first time somebody uses LeafPeek, it asks whether they want to tell it about themselves in the game, by showing it a few of the game's windows. From that LeafPeek keeps a lasting "profile". Other things can build on it, first of all sharing market records with one's guild and friends (see References).

What the player may show, each part optional:

- the names of their characters on each server, by sharing the screen before a character is chosen;
- their guild;
- their friends list;
- their block list;
- perhaps later: the whole inventory, the storage kept by an NPC, and more.

## Product changes

- **Added:** an introduction at the first use that asks for these parts one by one. Each can be left out, and so can the whole.
- **Added:** a profile that keeps what was read and is there at the next visit.

## Out of scope

- Sharing market records, and proving that a character belongs to the player. Both have items of their own (References).
- Any work beyond this request, until the owner takes it up.

## Constraints

- Everything is optional. Privacy Mode and Privacy Mode Isolation are planned, and hold for the profile too: a player can keep it in their browser alone, or not use it at all (the owner).
- The rules of design section 2 hold: LeafPeek learns all this from pictures of the screen only.
- The web app's plan says that no picture of the game ever reaches the server. The browser reads the windows.
- A friends list, a guild and a block list hold other players' names. The site's privacy notice has to say so before any of it is kept on the server.

**Questions of the owner's that the spec has to answer:**

1. How does the profile stay up to date? Players add and remove friends and change guilds after LeafPeek first read them.
2. How is a doctored picture or game screen kept from making somebody look like a friend or a guild member who is not?

**Questions found while writing this, not answered yet:**

1. Is this for the official web app alone, or also for LeafPeek on the player's own computer? The request says "the first time someone uses LeafPeek"; its purpose, sharing, exists on the site only. Assumed here: the web app.
2. Which of these windows can LeafPeek read today? None of the open items reads the guild's window, the friends list, the block list or an NPC's storage. Pictures of them would be needed first.

## Origin

The owner's request in the Windows session, 26 December 2026.

## References

- `2026-12-23-web-app-privacy-mode-and-privacy-mode`: how a player keeps data in their browser.
- `2026-12-23-web-app-history-is-kept-with-the`: how the site keeps a player's data with the account.
- The spec of `2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken`: what reaches the server, and what the privacy notice says.
- Design section 2: the rules on how LeafPeek may learn about the game.
