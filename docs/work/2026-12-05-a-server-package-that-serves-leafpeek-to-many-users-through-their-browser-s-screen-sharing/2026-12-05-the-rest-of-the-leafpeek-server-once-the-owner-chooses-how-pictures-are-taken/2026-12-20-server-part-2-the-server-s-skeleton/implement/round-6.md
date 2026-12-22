# Implement, round 6: round B, the container

This round covers **steps 12 to 15 of the plan, with their documents**. With it part 2 is built. It answers no rejection. It closes the note that the review of round A
left for step 12.

Branch `server-part-2`, worktree `.claude/worktrees/server-part-2`.

## What was done

1. **Step 12** (bffaf4fc). `container/start.ts` and `container/health.ts`. Next.js again took 18 seconds to stop with a sign-in that waited for Discord. A program that has
   not stopped after 7 seconds is now ended by force.
2. **Steps 13 to 15** (one commit). `Dockerfile`, `Dockerfile.dockerignore`, `compose.yaml`, `Caddyfile`, `.env.example`, the README's steps, and
   `npm run test:container`.
3. **`.github/dependabot.yml`**, in a commit of its own, with four entries: the app's four packages, its images (two), and the library's npm packages.
4. **Documents**: the app's `docs/design.md` and `docs/development.md`, the capability's gaps, the spec and the plan.
5. **The parents' planned capabilities** are now under `official-web-app/`, in their `capabilities.yaml` and in their specs' lists.

## What the plan or the spec got wrong

- **Going back accepted a backup that was cut off.** Cut off after its rows, it was put back without keys, checks and the 90-day rule, and the block said DONE. The
  block now looks for the line that ends every whole backup, in place of `test -s`.
- **Caddy does log failed requests**, with the player's address and Discord's `code` and `state` in the query. The Caddyfile takes that part out.
- **Docker gave a container 3 seconds to stop here, not 10.** `compose.yaml` now names the time.
- **The proxy does not wait for the server.** Docker would stop the two one after the other, which can take more than 10 seconds.
- **The server could have got the proxy's fixed address**, when it starts first. Docker now gives out only the upper half of the addresses.

## Departures

- Forced after 7 seconds, not "about 8": the database stops after the server, and all must fit into 10.
- Docker keeps at most 50 MB of log for each container. The spec did not ask for it.
- HTTP/3 is off, since it would need a UDP port.
- The README also has steps for hosting behind a domain, as the task asked. The warning not to do so yet stands before them.
- C33's look into the image is in `update.test.ts`, because only there a filled `.env` lies in the folder that the image is built from.

## How the tests were seen to fail

- Step 12: with no program to run; then with no limit on the stop (17,995 ms).
- Steps 13 and 15: with no Compose file. The cut-off backup failed against the spec's own block.
- Then one rule was broken at a time, and each made its test fail: `.env` let into the image; Caddy's log not filtered; the two headers passed on; a port of the server
  open; the proxy on the database's network; that network with a way out; another address for the proxy; empty settings accepted.
- Step 14: the same attempt as `leafpeek-app` reads the settings. That stays in the test.

## Measured on the owner's Mac (Docker with 8 cores and 12.7 GB)

| What | Value |
|---|---|
| The server's image | 138 MB packed; Docker lists 693 MB, which counts it packed and unpacked |
| Memory at rest | server 174 MB, database 54 MB, proxy 16 MB: 244 MB |
| Start until all are healthy | 3.8 seconds the first time, 3.4 after a stop |
| Building without a cache | 45 seconds, with the base images there |

By hand, once, in Playwright's Chromium through Caddy: signing in, the WebSocket, and a second tab that follows a sign-out. It passed.

## Results, 2026-12-22

| Where | Command | Result |
|---|---|---|
| app | `npm run library`, `npm test` | passed; 72 tests and the type check; npm reports 0 vulnerabilities |
| app | `npm run test:full` | passed; 280 database and 10 browser tests |
| app | `npm run test:container` | passed; 27 tests, 1 to 4 minutes |
| root | `npm test` | passed; 520 + 6 tests |
| root | `pytest` on `test_official_web_app_apart`, `test_web_library`, `test_built_app` | 28 passed |
| root | `check-rules leafpeek/`, `tcw validate` | no forbidden names; 0 errors |

## Not checked

- A real domain and certificate, the real Discord, Linux, Windows, an Intel or AMD processor, and a computer with 4 cores and 8 GB.
- The projects' own advisory pages: no request to GitHub was allowed. `npm ci` asked the npm registry.
- Whether Dependabot accepts its file: only GitHub can show it. The file was read as YAML.

## What is left

- The owner's QA plan (C36). The plan's text in the spec holds; the item's `QA plan` comment still says `server/`.
- `AGENTS.md` was left alone in this round; two lines about the app came in with 7de3fce5 meanwhile. Proposed beside them: after a change to the container's files or images, run `npm run test:container` in `official-web-app/`.
- Two copies of the app cannot run on one computer, because the proxy's address is fixed. That holds for the tests too.
