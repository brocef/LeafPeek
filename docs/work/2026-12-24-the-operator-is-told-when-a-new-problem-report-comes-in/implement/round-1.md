# Round 1

Branch and worktree `told-of-reports`, on top of `report-pictures` at `bdd5778d`. The item is still blocked by that one, which goes first.

**Built,** step by step as in the plan:

1. The setting `LEAFPEEK_DISCORD_WEBHOOK`, with a sentence that never repeats a wrong value.
2. Migration 0006, a table with one row and two times, and `shared/feedback-telling.ts`.
3. The message, in numbers and fixed words. Leaving out ideas is a change of the one line `TOLD`; the notice's sentence would then change too.
4. `/health` answers and then tells. The schedule is `hourly`.
5. The NOTE under the command's three lists, for a day.
6. Notice, `docs/design.md`, `docs/official-site.md`, `docs/privacy.md`, and the two capability records.

**Not done: the entry in `.env.example`.** The builder's brief kept that file closed. Two tests of `test/plain/example.test.ts` fail until this stands in its part for people:

```
# Where whoever runs the app is told that a player has reported or suggested something: the address of a webhook, which takes messages for
# one Discord channel (Server Settings > Integrations > Webhooks). A secret, since whoever has it can write there. Without it nobody is told.
# Used by: Docker
# Belongs in: .env.production.local
LEAFPEEK_DISCORD_WEBHOOK=
```

**Tests.** Each new behaviour was seen failing: before its code was there, or with the code broken on purpose (20 ways in `shared/feedback-telling.ts`, 2 in the route).

- `test/plain`: 902 passed, 2 failed, as said above. The type check passes.
- `test/database`, the 14 files that this touches or could: all passed, against the built app.
- `test/two-builds/deploy.test.ts`: 52 passed. `test/container/compose.test.ts`, only "the settings files": 14 passed.
- `check-rules` and `tcw validate`: nothing found.
- Not run: the browser tests, the other container tests, the full suite.

**What the plan got wrong** stands at its end. Neither `app/feedback/` nor `shared/feedback-store.ts` has changed (criterion 5).

**Open:** the notice's day is 25 December 2026. It has to be the day on which this goes online.
