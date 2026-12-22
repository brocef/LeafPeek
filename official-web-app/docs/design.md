# How the official web app is built

This describes the app alone. The library that it uses is described in [LeafPeek's design](../../docs/design.md).

"The spec" in the code's comments is the spec of the work item that built the app's first part: `spec/spec.md` in the folder
`2026-12-20-server-part-2-the-server-s-skeleton` under `docs/work/`. It was written when the app was called the LeafPeek server and its folder was `server/`.

## Apart from the library

Decided by the owner on 2026-12-22.

- LeafPeek is a general library for developers. This app is LeafPeek's own live site, which others may host or run on their own computer. It is nothing to
  build on.
- **The app uses the library through what the library offers everyone**: the package `@leafpeek/web`, and later the command `leafpeek host-process` and the
  share page's code. It imports no other file of the repository (`test/plain/imports.test.ts`).
- **The library never uses or names the app's code.** A Python test of the library fails when it does, and when the root's npm files hold the app.
- **It serves few players.** One modest computer, later with a limit and a queue. What pays off only for many players is left out.

## What it may do

- LeafPeek's rules about the game (section 2 of LeafPeek's design) hold here unchanged.
- It talks to Discord and to players' browsers, and to nothing else.
- It will receive only the pictures that a player chooses to share.

## The programs

- **Two programs.** Next.js serves the pages and the sign-in. The session program holds the WebSockets of signed-in players, and opens one only for the
  app's own address and a live session.
- **Postgres is the only channel between them.** Next.js changes the rows, and the session program asks every 2 seconds which of its sessions are still
  good. A WebSocket is closed within 5 seconds of its session's end, also when the database fails or goes silent.
- **What Next.js handles badly never reaches it** (`app/only-ours.ts`): requests that would fill the log or keep a connection for ever.

## Signing in

- **With Discord, through Better Auth,** which only `shared/sign-in.ts` names. None of Better Auth's own addresses is served.
- **Of a player the app keeps** the Discord id, the name and the picture's address.
- **A session** lasts 7 days from the last visit, and 90 days at the longest, which a rule in the database holds.

## The database

- The files in `database/migrations/` are applied in order, all in one transaction. Both programs start only at the number they expect.
- The files are numbered 1, 2, 3 and so on with no gap, which a test checks: a number left out and merged later would never be applied. A file is
  never edited once it is merged.

## Not yet

The container and its proxy, a limit on requests (so the app must not be open to the internet), and sharing the game.

## What reviews changed

- **The first part (2026-12-22).** A review asked for sign-in code of our own in place of Better Auth; the owner chose Better Auth.
- Another found that a connection listening for Postgres's notices can hang without a sign, so the session program asks every 2 seconds instead.
- A security review found that Better Auth reads a cookie's name more loosely than a browser does, so a neighbouring host could sign a visitor in to its
  own account. The app now picks its cookies out itself.
- An attacker's reading found that Next.js writes a stranger's words into the log, which the app now prevents.
- The review of the code found that a migration merged late would be skipped without a word; hence the test of the files' numbers.
