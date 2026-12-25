# Spec: whoever runs the site is told when something new was reported

Written on 2026-12-24 against `c314806e`, and `1fdae8f3` of `report-pictures`, which comes first. Paths are in `official-web-app/`.

## Capability changes

- **New,** `official-web-app/told-of-feedback`: as who runs the official web app, I get a message at Discord when players have reported or suggested something new.
- **Changed,** `official-web-app/read-feedback`: the command also says when the last message did not go out.

## Problem

A report lies in the database until somebody runs `npm run site -- feedback` (`scripts/site/feedback.ts`). Nothing says that one has come.

## Goals

1. The operator hears within about an hour that something came, of which kind, and how many are new.
2. The message, the errors and the logs hold nothing of a player.
3. Sending a report works exactly as before, whatever becomes of the message.

## Non-goals

Telling players of a new state; telling of faults of the site; reading or answering reports at Discord; a choice of several ways.

## Design

### 1. The way: a message in a Discord channel of the operator's own

A **webhook** is an address, made in a channel's settings, that takes messages for this one channel.

| Way (none costs anything but Vercel's) | To set up | The secret | Who learns what | When it fails |
|---|---|---|---|---|
| **Discord webhook** | A channel, its webhook, one setting | At Vercel | Discord: something came, how many | Tried again; the command says so |
| Mail, as by [Resend](https://resend.com/docs/knowledge-base/account-quotas-and-limits.md), 100 a day | An account and a key at one more company | At Vercel | That company: the same, and the operator's address | The same, or it lands in the spam folder |
| [Supabase's webhook](https://supabase.com/docs/guides/database/webhooks.md) | A trigger, made by hand | In the database | The whole row with the player's words, unless we write a function of our own | Lost |
| Vercel's own | [Alerts](https://vercel.com/docs/alerts.md) need a paid plan; its [other messages](https://vercel.com/docs/notifications.md) are of Vercel's events, not ours | – | – | – |
| The operator's computer asks | A scheduled task there | None new | Nobody | Nobody notices; nothing comes while it sleeps |

**Discord,** because the operator has it on the phone, the site deals with Discord already, and no company, account or package is added.

### 2. When

**The scheduled call of `/health` sends it, not the player's request.** `report-pictures` has Vercel make this call once a day. It becomes once an hour, about 740 a month; [the free plan](https://vercel.com/docs/schedules/limits.md) allows 5,000, and starts each up to 15 minutes late.

- **Many reports in a row make one message.** A report counts once it is a minute old, so that one which is just being saved is not passed over.
- **At most one message in 40 minutes,** however often `/health` is asked. After a failed try, 6 hours: Discord asks not to go on calling a webhook that is gone.
- **Two calls at once send one.** The first notes its try in a table with one row, `feedback_telling`; the second then finds nothing to do. Tried in Postgres 17: of eight at once, one got the numbers.
- **`/health` answers first,** and the message goes afterwards. Discord has 5 seconds.
- **Told is only what Discord confirms.** When its answer is lost, the same news can come twice.

### 3. What it says

> LeafPeek: something new has come in: 2 problems, 1 idea. New in all: 3 problems, 1 idea. To read it: `npm run site -- feedback`

- **"New" is the state** that the command lists. A kind with none is left out; one alone is "1 problem". On a copy of the app the last sentence is left out, since the command is for the official site.
- **It is made of numbers and fixed words alone.** The question to the database asks for no words, details, id or account.
- **A failure writes one fixed line** with the error's name and code (`shared/log.ts`), never the webhook's address. Below its list the command then says: "NOTE: the message about something new, of 2026-12-24 09:03 UTC, did not go out. Look at the webhook (docs/official-site.md)."

### 4. The setting, also on a copy

`LEAFPEEK_DISCORD_WEBHOOK`, a secret. **Without it nothing is sent,** so a copy that somebody else runs tells nobody until they set it. Anything but `https://discord.com/api/webhooks/<number>/<word>` stops the start, with a sentence that does not repeat it. For tests `http://localhost` is taken too.

### 5. The privacy notice

Discord gets nothing about a player, so "We give it to nobody else" stays true. **A sentence is added all the same,** since the notice lists what Discord learns:

> **Discord** learns that you sign in to LeafPeek, and when. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they say.

The day at the top changes. The notice for copies stays: whoever runs one answers for it.

## Open for the owner

**Ideas too?** Proposed: yes, since they are few and the message names the kind. The other answer leaves ideas out of the message, and sends none for an idea alone.

## Acceptance criteria

1. One problem and two ideas, over a minute old: one call of `/health` sends one message, with exactly the text of section 3 for these numbers. A second call sends none.
2. A report under a minute old, one that is not `new`, and an empty table send nothing.
3. Eight calls at once send one message. Something new 39 minutes after the last message sends none, after 41 minutes one.
4. When Discord answers 404, 429 or 500, or not within 5 seconds, `/health` has answered 200 before. The same news is not tried after 5 hours, and is after 7. The command shows the NOTE until a message has gone out.
5. This work changes neither `app/feedback/` nor `saveFeedback`.
6. With marks in a report's words, details, account and id and in the webhook's address, no message and no output of the server holds one, also after each failure of criterion 4.
7. Without the setting no message is sent and no row changes. With a wrong one the program ends at its start with code 2, and its output does not hold the value.
8. The new table is closed to Supabase's web access, and holds two times and nothing of a player.
9. The official notice holds the sentence of section 5 and the new day. That for copies is unchanged.
10. `vercel.json` calls `/health` with a GET once an hour.

## Risks

- **The webhook is deleted, or Discord is away.** The reports are safe in the database, and the command shows the NOTE.
- **Vercel's schedules are [in beta](https://vercel.com/docs/schedules.md).** The pictures depend on them too; `docs/official-site.md` says where to see the last run.
- **The phone stays silent.** The set-up includes the channel's notifications.

The QA plan stands at the end of the plan, after the owner's own steps.

## After the review (2026-12-24): these hold over the text above

1. **The NOTE of the command** is shown only while the failed try is less than a day old. While news waits, a new try comes within about 7 hours, so an older one says nothing any more: the reports were dealt with, or the setting was taken away. Criterion 4 is changed to that.
2. **Goal 1 holds while Discord answers.** After a failed try the news waits for up to about 7 hours, also when the webhook was mended meanwhile. The owner's page says so.
3. **The message is sent as `Content-Type: application/json`.** The test's server refuses anything else, as Discord does. Without this every criterion could pass and no message arrive.
4. **The message is shorter:** "LeafPeek: something new has come in: 2 problems, 1 idea. To read it: `npm run site -- feedback`". The numbers in all are left out; the command says them.
5. **For copies of the app** there are no pages of their own about this: the setting stands in the list of settings with one sentence, and is off without it.
6. **A process asks the database at most once a minute** whether there is news, since that is often enough.
7. **`docs/official-site.md`:** how to switch it off (delete the setting and deploy, then delete the webhook; if its address got out, the webhook first); that a wrong address stops a deployment with "/health answers 500"; and to look after the first message whether Vercel's logs show the webhook's address. Until that is known, no assistant reads those logs.
8. **QA:** opening `/health` a minute after a report brings the message at once. The hourly call is looked at too, since a missing setting or schedule shows no NOTE.
9. **After the review of the program (2026-12-24):** the NOTE says that Discord did not confirm the message, since it can have arrived while its answer was lost. Addresses at `canary.discord.com` and `ptb.discord.com`, Discord's two trial versions, are taken too. The owner's page says that the message can already come during the deployment.
