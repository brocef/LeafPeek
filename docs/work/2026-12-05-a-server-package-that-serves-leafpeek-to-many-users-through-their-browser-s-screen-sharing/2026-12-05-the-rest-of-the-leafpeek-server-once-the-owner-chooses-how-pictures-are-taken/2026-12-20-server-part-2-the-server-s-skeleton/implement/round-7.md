# Implement, round 7: the findings of round B's review

This round answers the review of 2026-12-22 (18:25 UTC): its six findings and its four noted points.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## The six findings

1. **The Caddyfile** is now inside the proxy's image. Every `up --build`, update and going back brings in the rules that are there. Caddy looks at them during the
   build, so rules it refuses end in STOPPED while the site still runs.
2. **A bad first database password**: a small container, `settings`, runs `readSettings()` and ends. The database starts only after it ended well. The rules still
   stand only in `shared/settings.ts`. The README's command for the log now names `settings` too.
3. **File modes** are set during the build: everybody may read, only root may change. The test also found that Next.js writes files that everybody may change; that
   is gone too.
4. **The secrets test** now also looks at what Docker is handed for the build, and finds a `.env` there.
5. **The README**: a command that opens `.env` on each system; what to do at "Pool overlaps", with the new setting `LEAFPEEK_NETWORK`; how to start again when
   going back fails. The update block refuses a branch before it does anything.
6. **`dependabot.yml`** allows all packages that the app runs on, by their kind and not by name. In a commit of its own (8933b1e9), with a test.

## Three more, from a trial on Windows

7. **The backup folder**: `mkdir -m 700` ended with 1 in Git Bash and stopped the update. The block now uses `mkdir -p` and then `chmod 700`. A folder that was
   there before with other permissions becomes 0700 too, which it did not before.
8. **A port that is taken**: the README names both sentences of Docker. The one of Windows is from memory.
9. **A Node that is too old**: `engine-strict` in `.npmrc`, so that installing the packages fails and names the version. It does not help somebody who installed the
   packages with a right Node and then changes to an older one.

`docs/development.md` says that the tests that use SIGTERM cannot pass on Windows.

## The four noted points

- **A restore that dies midway: true, and repaired.** With the terminal closed midway, 36 of 47 rules were kept as if all was well. The block now sends one more
  line after the backup, and the same transaction fails when that line did not arrive.
- **A migration of more than 2.5 minutes**: `docs/development.md` tells whoever writes one to raise `start_period` in the same change.
- **Rootless Docker**: the README says that it cannot open ports 80 and 443.
- **Caddy's certificate code**: left as it is. Tried with a made-up authority and no network: Caddy wrote an address only for a request with the check's
  right secret, which the authority sends, and when its own file was broken. A stranger's request left no line.

## Departures

- **The image is built in more stages.** The packages no longer depend on the app's code. Before, each new version left about 900 MB in Docker's cache, on a small
  server too. Now a repeated run of all container tests adds about 70 MB.
- **`LEAFPEEK_NETWORK` is a new setting.** Without it people would have to edit `compose.yaml`, which can then stop the next update.

## How the tests were seen to fail

- Before the repairs: the weak and the shared password; the other network; the modes (the server did not start); the lost ignore rule (five files found); the
  proxy's rules forward, back, refused and by hand; the branch; React in `dependabot.yml`.
- Points 7 and 9: the folder stayed 0755; npm installed with a wrong Node.
- Each repair broken again: no wait for `settings`; no look at Caddy's rules; no last line in the restore; modes only added, not set; keys left in the proxy's
  image.
- In the first two of these many later tests failed as well, since each test begins where the one before ended.

## Results, 2026-12-22

| Where | Command | Result |
|---|---|---|
| app | `npm test` | 74 passed, and the type check |
| app | `npm run test:full` | 280 database and 10 browser tests passed |
| app | `npm run test:container` | 37 passed, 2 minutes 58 seconds |
| root | `npm test` | 524 + 6 passed |
| root | `pytest` on `test_official_web_app_apart`, `test_web_library`, `test_built_app` | 28 passed |
| root | `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

Docker's build cache on the owner's Mac grew from 21.65 to 60.95 GB, nearly all before the image's build was split. No container, network, volume or image of the
tests is left.

## Not checked

- Dependabot's reading of `dependency-type: production`, above all that it lets security pull requests through for packages that come with others. This is from
  memory: no request to GitHub was allowed.
- Linux, Windows, a real domain, and older versions of Docker Compose than 5.5.1.
- The README's commands that open `.env`.
