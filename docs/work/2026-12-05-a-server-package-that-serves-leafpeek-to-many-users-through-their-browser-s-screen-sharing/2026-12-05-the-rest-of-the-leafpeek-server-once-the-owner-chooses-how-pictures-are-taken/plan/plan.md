# Plan: the rest of the LeafPeek server

The spec designs the server as of 2026-12-20 and splits it into parts. This item is built through its child items, one per
part. Each child goes through its own stages (request, spec, plan, implement, review, qa), and its own spec writes the exact
field layouts of the messages it builds, within the rules of this spec's message table. This item writes no code.

Part 6 of the spec is split into two child items, 6a and 6b, because its Python half needs only part 1 while its browser
half needs part 4: a blocker applies to a whole item, so one item would hold the Python half back.

## Steps

1. **Create the child items, with their blockers** (done on 2026-12-20; this step records them). Each child's request names
   the spec's criteria it must meet. The folders are inside this item's folder, named `2026-12-20-server-part-<n>-…`.

   | Part | Child item (folder name begins) | Criteria | Blocked by |
   |---|---|---|---|
   | 1 | `server-part-1-the-host-process-for-a` | 1 to 7 | nothing |
   | 2 | `server-part-2-the-server-s-skeleton` | 8 to 15 | nothing |
   | 3 | `server-part-3-the-launcher-and-a-pool` | 16 to 21 | parts 1 and 2 |
   | 4 | `server-part-4-sharing-the-game-on-the` | 22 to 32 | part 3; the font-set item; plugin-architecture part A |
   | 5 | `server-part-5-limits-the-record-of` | 33 to 37 | part 4 |
   | 6a | `server-part-6a-sending-less-the-python` | 38; the Python checks of 39 and 42 | part 1 |
   | 6b | `server-part-6b-sending-less-the-browser` | 39 to 42 | parts 4 and 6a |
   | 7 | `server-part-7-the-development-share-s` | 43 and 44 | part 6b |
   | 8 | `server-part-8-kept-between-visits` | 45 to 47 | part 4 |
   | 9 | `server-part-9-kept-pictures-only-with` | 48 | part 8 |
   | 10 | `server-part-10-for-operators-docs` | 49 to 52 | parts 5, 6b, 7, 8 and 9 |

   Done when: `tcw work show` on this item lists the eleven children, and each shows the blockers above
   (`tcw validate` reports 0 errors).

2. **Record the items outside this one** (done on 2026-12-20).
   - Plugin-architecture part C (`2026-12-15-the-overlay`) is blocked by part 4 instead of this whole item: it can start
     once the WebSocket and the pages exist. It can finish only after part 8 (`/settings` and `/logs`); its comment of
     2026-12-20 says so.
   - The public server item (`2026-12-15-a-free-public-leafpeek-server-…`) is blocked by parts 9 and 10.
   - The font-set item (`2026-12-12-choose-the-font-set-at-run-time-…`) is raised to medium priority, and it decides `B`'s
     fields together with part A (comments of 2026-12-20 on both).
   - The server's pages item (web redesign) stays blocked by this item; it gives each page its look after the part that
     builds the page (the spec's "The server's pages and the pages item").
   Done when: `tcw work show` on part C and on the public server item shows those blockers.

3. **Build the parts in this order, one or two at a time:** 1, 2 and 6a first (independent of one another), then 3, then 4
   (once the font-set item and part A are done), then 5, 6b and 8 in any order, then 7 and 9, then 10. Each part is
   merged on its own after its review and a full test run. Parts that add a dependency (2, 3, perhaps 4 and 6b) or the
   launcher (3) stay unmerged at qa until the owner has reviewed them (standing rule).
   Done when: every child is completed.

4. **Close this item.** When every child is completed, check this spec's criteria 1 to 52 against the children's qa
   rounds (each criterion passed in the child that owns it), then move this item through review and qa.

## Documentation Sync

Every documentation entry that fires is updated by the child that makes the change, in the same change. Evaluated for
the whole item:

- `README.md` [Public-API], [Public-CLI-API]: fires in part 10 (the recommended way to use LeafPeek becomes the server) and
  part 7 (`leafpeek browser-check` without `--shared` is gone).
- `README.md` [Public-Engine-API], `examples/`: fires only if part 6a changes an exported name (area pictures); its plan
  decides.
- `examples/web_page.py`, `docs/displays.md` [Public-Display-API]: fires in parts 1, 4, 6a and 7 (the host process's
  messages, the server as a display, the development share).
- `docs/plugins.md` [Public-Plugin-API]: fires in part 1 if plugins see `TZ` or log differently on a server, and in part 3
  (the memory limit and no network for plugins on a server).
- `docs/design.md` [Design-Decision]: fires in every part that settles a decision named in the spec (sections 5.5, 12.5,
  15); part 10 checks the whole.
- `CONTRIBUTING.md` [Development-Workflow]: fires in part 2 (running `server/` and its tests locally) and part 7 (the
  development share's page).
- `AGENTS.md` [Agent-Rules]: fires in part 3 (the launcher is reviewed by a person, as the platform layer is) and part 4 (the
  share kit likewise).
- `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`: do not fire (no recordings, tables or item pictures change).
- `docs/compatibility.md` [Compatibility]: fires in part 4 (a new way pictures arrive) and part 6b (what halving supports).
- `docs/release-notes/upcoming/<folder>.md` [User-Visible]: each child that players or plugin authors notice writes its own
  file, named after its folder.

## Verification

What tests cannot check, and who checks it:

- **Live sharing** (criteria 24 and 41): the owner, on the Mac with the game open, on a local server; part 6b's upload
  measurement while trading in a shop. A miss of criterion 41 goes to the owner.
- **Discord sign-in against the real Discord** and **self-hosting** (criteria 15 and 52): the owner, with a Discord
  application registered for the server's address.
- **The launcher's rights in a real container** (part 3): checked in the container by part 3's tests, and the result
  written in part 3's implement round; the owner reviews the launcher before it is merged.
- **The 20-player measurement** (part 10): a script on the machine named in `docs/server.md`.
- **A player on Windows**: the owner's Windows check, once parts 4 and 6b exist; until then the spec's assumption that
  Chrome on Windows works (owner, 2026-12-15) stands.
