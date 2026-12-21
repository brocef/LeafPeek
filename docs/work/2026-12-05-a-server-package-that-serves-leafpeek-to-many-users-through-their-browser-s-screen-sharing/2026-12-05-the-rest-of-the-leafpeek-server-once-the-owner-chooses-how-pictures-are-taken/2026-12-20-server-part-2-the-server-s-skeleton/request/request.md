# Server part 2: the server's skeleton: server/ in the workspace, Next.js and the session program, Discord sign-in, Postgres, the container

## What and why

Part 2 of the LeafPeek server (parent item, "Parts"). The server's skeleton: `server/` as a workspace of the root `package.json`; Next.js for pages and sign-in and a separate Node session program for WebSockets, from one image (decision 2); sign-in with Discord through Better Auth, if this item's plan confirms it fits (decision 3), and the sign-in page; Postgres with `pg` and numbered SQL migrations run once under a lock; the session program's WebSocket that refuses what criterion 10 names and closes revoked sessions; the channel from Next.js; the container image, the Compose file with the reverse proxy at a fixed address, `.env.example`; `web/next-check` removed.

## Product changes

A player can sign in to a LeafPeek server with Discord and sign out (nothing to share yet).

## Out of scope

Sharing and host processes (parts 3 and 4); the look of the sign-in page (the server's pages item).

## Constraints

- Design: the parent's spec (`../spec/spec.md` from this item's folder). Its "Decisions taken without the owner" stand. Exact message layouts are written in this item's own spec,
  within the rules of the parent's message table.
- Acceptance: the parent's criteria 8 to 15.
- Adds npm and system dependencies: each waits for the owner's review before it is merged (standing rule). This item's plan must first check Better Auth's state and fit, its Discord scope (`identify` only), and how the session program checks a session without Next.js; if it does not fit, the plan comes back with the reason before another library is chosen.

## References

- the parent's spec (`../spec/spec.md` from this item's folder): the design, the criteria, "Parts", and the review rounds of 2026-12-20.
- The parent's QA plan (its comment of 2026-12-20).
