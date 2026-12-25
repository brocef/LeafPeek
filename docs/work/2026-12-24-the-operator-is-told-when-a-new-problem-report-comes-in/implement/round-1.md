# Round 1

Branch and worktree `told-of-reports`, on top of `report-pictures` at `bdd5778d`. The item is still blocked by that one, which goes first.

**Built,** step by step as in the plan:

1. The setting `LEAFPEEK_DISCORD_WEBHOOK`, with a sentence that never repeats a wrong value.
2. Migration 0006, a table with one row and two times, and `shared/feedback-telling.ts`.
3. The message, in numbers and fixed words. Leaving out ideas is a change of the one line `TOLD`; the notice's sentence would then change too.
4. `/health` answers and then tells. The schedule is `hourly`.
5. The NOTE under the command's three lists, for a day.
6. Notice, `docs/design.md`, `docs/official-site.md`, `docs/privacy.md`, and the two capability records.

The entry in `.env.example` came last, once the builder was allowed to open that file.

**Tests.** Each new behaviour was seen failing: before its code was there, or with the code broken on purpose (20 ways in `shared/feedback-telling.ts`, 2 in the route).

- `npm test`: 905 passed, and the type check passes.
- `test/database`, the 14 files that this touches or could: all passed, against the built app.
- `test/two-builds/deploy.test.ts`: 52 passed. `test/container/compose.test.ts`, only "the settings files": 14 passed.
- `check-rules` and `tcw validate`: nothing found.
- `test/browser/pages.test.ts` and `delete.test.ts`, which open the notice: 41 passed.
- Not run: the other browser and container tests, the full suite.

**What the plan got wrong** stands at its end. Neither `app/feedback/` nor `shared/feedback-store.ts` has changed (criterion 5).

**Open:** the notice's day is 25 December 2026. It has to be the day on which this goes online; `docs/official-site.md` says so before the deployment.

**Also changed:** what the command and the comments call the site's look for old pictures, since it is hourly now. What the code does there is as it was.
