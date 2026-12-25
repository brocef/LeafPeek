# Plan: whoever runs the site is told when something new was reported

Paths are in `official-web-app/`. Start from `main` once `report-pictures` is in it: this uses its `vercel.json`, its `/health` and its `test/plain/schedule.test.ts`. When its last migration is not 0005, take the next number here. No package is added.

## Step 1: the setting

**Files:** `shared/settings.ts`, `.env.example`, `settings/env.production.local`, `compose.app.yaml`; `test/settings.ts`, `test/plain/settings.test.ts`, `test/plain/settings-files.test.ts`.

- `readSettings` gives `webhook?: string`, checked by a function beside `contactProblem`. It takes `https://discord.com/api/webhooks/<digits>/<letters, digits, _ and ->`, and the same path at `http://localhost:<port>`.
- The sentence says what the value must look like and where to copy it, and never repeats it.
- The Docker file hands it to the server as `${LEAFPEEK_DISCORD_WEBHOOK:-}`, as `LEAFPEEK_CONTACT`.
- `test/settings.ts` gets two wrong values with a mark in `BROKEN`, so the tests of the start cover criterion 7.

**Done when** `npm test` passes, and `test/database/next-start.test.ts` ends with code 2 for both.

## Step 2: the table, and the choice of what to tell

**Files:** `database/migrations/0006-feedback-telling.sql`, `shared/database.ts` (`NUMBER`), `shared/feedback-telling.ts`; `test/database/feedback-telling.test.ts`, `test/database/kept.test.ts`.

The table, closed by row level security without a policy as the others:

```sql
create table feedback_telling (
  only_row boolean primary key default true check (only_row),
  tried_at timestamptz,
  up_to timestamptz not null default '-infinity' -- all that came until then was told
);
insert into feedback_telling default values;
alter table feedback_telling enable row level security;
```

`takeNews(database)` is one statement, tried on 2026-12-24:

- It sets `tried_at = now()` when the last try is long enough ago and a `new` report has `created_at` after `up_to` and at least a minute ago. It returns for each kind how many came since `up_to` and how many are new in all, both without the last minute.
- Long enough is 40 minutes, or 6 hours when `up_to < tried_at - interval '1 minute'`: then the last try failed.

`toldNews(database)` sets `up_to = tried_at - interval '1 minute'`. `failedAt(database)` gives `tried_at` when the last try failed, else nothing.

**Tests:** criteria 2, 3 and 8. They move the times in the rows and never wait. For eight at once they use eight connections. `kept.test.ts` lists the three new columns; `whatIsOpen` finds the table closed.

## Step 3: the message

**Files:** `shared/feedback-telling.ts`; `test/plain/telling-words.test.ts`, `test/database/feedback-telling.test.ts`.

- `newsWords(news, official)` makes the text of the spec's section 3.
- `tellOfNews(database, webhook, official)` calls `takeNews`, sends, and calls `toldNews` after an answer from 200 to 299. It never throws.
- It sends a POST to the webhook with `?wait=true`, since otherwise Discord reports no message that it did not save. The body is `{ content, allowed_mentions: { parse: [] } }`, with `redirect: "error"` and `AbortSignal.timeout(5000)`.
- Any failure is `log("it is not confirmed that anybody was told of what is new", { error })`. For another answer the error has the code `HTTP_<status>`. No body of an answer is read.

**Tests:** the words for one, several and no idea, and for a copy. With a small server on `localhost` in Discord's place: criteria 1, 4 and 6. For "no answer" that server keeps the request open, and the limit is an argument with 5,000 as its default.

## Step 4: `/health` tells, once an hour

**Files:** `app/health/route.ts`, `vercel.json`; `test/plain/schedule.test.ts`, `test/database/next-start.test.ts`.

- After the database has answered, and only with the setting, the route gives `tellOfNews` to `after` from `next/server`.
- The schedule `old-pictures` becomes `hourly` with `0 * * * *`. Its test then asks for once an hour in place of once a day.

**Tests,** with Next.js as built and the small server: criterion 1; `/health` answers 200 while that server still holds the message back; without the setting nothing arrives and the row is unchanged; the output holds no mark.

## Step 5: the command

**Files:** `scripts/site/feedback.ts`, `test/database/feedback-command.test.ts`.

The three lists (`feedback`, `--all`, `for-assistant`) end with the NOTE when `failedAt` gives a time, also when nothing is new.

## Step 6: notice, documents and records, in one commit with step 4 or before it goes online

| File | What |
|---|---|
| `app/privacy/Notice.tsx` | The sentence of section 5; `CHANGED`. `test/database/privacy.test.ts` looks for it on the official notice, and that the copy's has none |
| `docs/design.md` | "Feedback": the way, the hourly call, the limits, that the request of a player has no part in it; the other ways and why not. "The privacy notice" stays |
| `docs/official-site.md` | A section "Being told of something new" with the owner's steps below, how to switch it off, and what the NOTE means. "Pictures that go by themselves": hourly, and the schedule's new name |
| `README.md` | The setting, for whoever runs a copy |
| `docs/privacy.md` of the repository | "Discord learns": the same as in the notice |
| `docs/capabilities/official-web-app/` | `told-of-feedback` is new; `read-feedback` names the NOTE |

**Documentation Sync:** of the project's entries only [Privacy] fires. The repository's `README.md` and the release notes stay: no player of LeafPeek sees a change.

## Verification

- `npm test` and `npm run test:full` here, `npm run test:container` for the changed Docker file, `check-rules` and `tcw validate`.
- `git diff main -- app/feedback shared/feedback-store.ts` is empty (criterion 5).
- **What no test sees:** that Vercel runs the schedule, and that Discord takes the message. The owner's QA shows both.

## What the owner does, once

Nobody else can do steps 1 to 3, since the webhook's address is a secret. Never paste it into a chat, a file or a command.

1. **Discord:** in a server of your own, make a channel that only you can see, such as `leafpeek-reports`. Set its notifications to "All Messages", also on the phone.
2. **Discord:** Server Settings > Integrations > Webhooks > New Webhook. Choose the channel, and press "Copy Webhook URL".
3. **Vercel:** the project > Environment Variables > add `LEAFPEEK_DISCORD_WEBHOOK` as type **Secret**, for Production only, and paste the address as its value.
4. **This computer:** `npm run site -- deploy`. A setting counts only for versions that are made after it.

**To switch it off:** delete the webhook at Discord, which works at once. Then delete the setting at Vercel, and deploy.

## QA plan

For the owner, with the new version online and the webhook set. Needed: the phone with Discord, and an account on the site.

1. Send a problem and two ideas on https://leafpeek.app. The page says as before that each was sent.
2. Within an hour and a quarter the phone shows one message for all three, or two when the hourly call fell between them. Nothing that you wrote stands in it.
3. Run `npm run site -- feedback`: it lists as many as "New in all" says.
4. Read "Where, and who can see it" on https://leafpeek.app/privacy: is the new sentence plain?
5. Set the three to `done`. No further message comes.

Not tested by hand: a failure at Discord, which the tests cover.

## After building (2026-12-24): these hold over the text above

- **Step 2:** `takeNews` counts only what came since the last message, as the spec's "After the review" asks. It also returns the time of its try, and `toldNews` takes it: a confirmation that comes after another try has begun does not count for that one.
- **Step 3:** `tellOfNews` looks at most once a minute in a process, and calls `tellNow`, which does the work. The line in the log names the cause of a failed connection.
- **Step 6:** `README.md` stays, since copies get no pages of their own about this. Switching off begins with the setting and a deployment, not with the webhook.
- **Files not named above that had to change:** `test/webhook.ts` (the server in Discord's place), `test/database/migrate.test.ts` and `test/database/supabase-postgres.test.ts` (they list the tables), `test/container/compose.test.ts`.
