# Round 3: `.env.example` stays

It answers no rejection: the owner decided on 2026-12-22, after round 2, that `.env.example` stays and lists every setting. Same branch and worktree.

## What was done

- `official-web-app/.env.example` is a list to read: for each setting its purpose, how to get a value, who uses it, and the file it belongs in. What programs give each other stands in a part of its own.
- `test/plain/example.test.ts` compares it with what the code, the scripts, Compose's files and the `Caddyfile` read, both ways, and with the settings files.
- The patterns in `settings/` stay apart from it: made from one text, each local file would have shown settings that its reader does not need.

## Tests

- `npm test`: 154 passed, and the type check. `tcw validate`: 0 errors.
- Broken in six ways, each noticed: a new setting in the code, one in Compose, one that nothing reads, the setting for names switched on, a value for a secret, a wrong user.
- **Not run again:** `test:full` and `test:container`, which passed in round 2. Since then only a list that no program reads, documents and plain tests changed.

## What the plan got wrong

- It took `.env.example` away. Where round 2 says that it is gone, this round replaces it.

## Known

- The test finds a setting by the ways in which this app reads one: `process.env`, `environment`, `read("…")`, and a name beginning with LEAFPEEK_ or DISCORD_ alone in quotes.
  A setting read in a wholly new way would pass unnoticed.
