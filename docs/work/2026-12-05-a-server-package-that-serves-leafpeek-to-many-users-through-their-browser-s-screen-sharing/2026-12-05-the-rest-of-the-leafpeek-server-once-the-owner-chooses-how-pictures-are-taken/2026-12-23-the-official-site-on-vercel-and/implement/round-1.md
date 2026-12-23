# Round 1: the command that brings a version online

Branch `site-command`, worktree `.claude/worktrees/site-command`. Paths are inside `official-web-app/`. This round is the plan's step 4, and of step 5 only `docs/official-site.md`. Steps 1 to 3 were built on `site-database` and `official-site`, and this round does not tell of them.

## What was done

| Commit | What |
|---|---|
| `9958d28f` | `npm run site -- prepare` and `deploy` (`scripts/site.ts`, `scripts/site/`), `vercel.json`, the pattern `settings/env.site.local`, tests with stand-ins |
| `71197231` | `docs/official-site.md`; the owner's steps in the spec, shorter |
| `402c5947` | The protection is looked at before anything is built. A stranger's questions come before the database is touched. After the switch the way back is printed. A commit without the reader's worker goes up without the reader |
| `2a493f0a` | `prepare` does not go on without a key; one sentence after a failure that also fits the first version |

- **The owner has six steps** in place of seventeen. `prepare` hands the two secrets to Vercel through standard input; the key is typed without being shown.
- **No package was added.** Neither `vercel` nor `supabase` was run for real: of `vercel` only its help and version were read.

## Tests

- `test/two-builds/deploy.test.ts`: 42 passed. `test/plain/prepare.test.ts`: 10 passed.
- All plain tests: 392 passed. **Two files could not be loaded,** `pages.test.ts` and `sharing.test.ts`, and the type check says nothing about the library, because the library is not built in this worktree. They have to be run on the joined branch.
- `tests/test_official_web_app_apart.py`: 5 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.
- **Tried at `402c5947`, from a fresh clone,** with the real npm, Python and `next build`, and stand-ins for `vercel` and the database: all seven steps went through, with 11 reader's files of 30 MB.
- **Not run:** `test:full` and `test:container`.

**Each rule broken once:** 23 changes to the code, and a test failed for 22 of them. The one that passed, a `vercel` with a much lower first number, then got a case of its own. The tests for the last commit were seen failing before it.

## Where it departs from the plan

- **`prepare` asks for the key alone.** The pooler's address, the project and the team stand in the pattern: none is a secret.
- **The stand-ins** are `test/site/programs.mjs`, for `npm` and Python too. They answer by themselves, and not from a `next start`.
- **`sharp` is taken out of the clone** before the build. It is Next.js's program for resizing pictures, made for a Mac, and the app does not use it.
- **`LEAFPEEK_SITE_CLOSED`:** only the word `no` opens the site. In the spec a missing line did, so a lost line would have switched the check off.
- **The project's settings at Vercel** are read with `vercel api`, since the form of its answers is documented.
- `.env.example` and the tests of the settings files now know the third file.

## What the spec and plan got wrong

- **"The site stays as it was" after any failure** (goal 3) is not true after a migration, nor after the switch. The spec now says what holds.
- **`vercel build` keeps files outside its result** and only names them in `.vc-config.json`. Looking at the result's folder alone would have missed a settings file. The command reads those names too.
- **The project's own `vercel.app` address may have no version yet.** Vercel then says `DEPLOYMENT_NOT_FOUND`, which counts as nothing of ours.

## Left

**For the item of the opening**

- An older commit of `main` can be sent, over a newer version.
- After `prepare --new-password` the version that is live cannot reach its database until the next `deploy` has ended.
- Ctrl+C in the last step does not say clearly that the new version is live.
- A version from before a migration may not start on the changed database, also after `vercel rollback`.

**Only the first deployment can show**

- What the newer `vercel` prints and builds: only 59.20.0 was here to read, and the command asks for 65.12 or newer.
- Whether the project's Root Directory is empty, as it must be. The command looks.
- Whether `%2f` reaches `proxy.ts` as it was sent, and whether Vercel passes the reader's headers on unchanged.

**Of step 5:** `docs/design.md`, `docs/development.md`, the line in `README.md`, and the parent's spec.

**Of the tests:** one against a real `next start`, and one for Ctrl+C.

No entry of `tcw work docs` fires for players: nobody but the owner can see the site.
