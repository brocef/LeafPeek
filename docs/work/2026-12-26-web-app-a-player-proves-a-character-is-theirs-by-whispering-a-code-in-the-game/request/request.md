# Web app: a player proves a character is theirs by whispering a code in the game

**A stretch idea for the backlog** (the owner, 26 December 2026): hard to deliver, powerful if done right, and not to be built any time soon.

## What and why

A player of the official site can say that a character is theirs, but the site cannot know it. A whisper can come only from somebody who is logged in with that character. So the site gives the player a random code, and the player whispers it to a character that belongs to LeafPeek. That would be a strong sign that the LeafPeek account and the character belong to the same person.

As the owner describes it: LeafPeek has a new MapleStory account for each server, with somebody logged in and playing. A player who wants to be verified signs in to LeafPeek, gets a random code, and whispers it to that account's character.

## Product changes

- **Added:** a player can have a character verified, and LeafPeek can treat a verified name differently from one that was only typed or read from a picture.

## Out of scope

- Everything beyond this request, until the owner takes it up.

## Constraints

- The rules of design section 2 hold for LeafPeek's own characters as for everybody's: no program sends input to the game, reads its memory or its network traffic. A person plays them, and what LeafPeek learns of a whisper it reads from the screen.
- Whether the game's Terms of Service allow accounts for this purpose has to be looked at first.
- Reading chat, whispers above all, is still open in design section 18, question 5.
- A whisper reaches LeafPeek only while somebody is logged in on that server.

## Origin

The owner's idea in the Windows session, 26 December 2026.

## References

- `2026-12-26-web-app-players-share-their-market-records-with-everyone-their-guild-friends-or-a-list`: sharing within a guild or among friends is where a proven name matters most.
- `2026-12-26-web-app-a-game-profile-that-the-player-may-set-up-on-first-use`: the profile whose character names could be verified.
- Design section 2 (the rules) and section 18, question 5 (chat).
