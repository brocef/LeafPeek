# Spec: the official site has terms of use

## Capability changes

- **New:** `official-web-app/terms-of-use`, reading the rules for using the site.
- **Changed:** none. The privacy notice gains one link, which its capability need not name.

## Problem

- The site has a privacy notice (`official-web-app/app/privacy/page.tsx`) and a page of licences, and nothing that says how the site may be used.
- `/robots.txt` answers 404, which a crawler takes as leave to fetch everything.
- The pages outside the interface link to the privacy notice alone (`official-web-app/app/Gate.tsx:6`), and the sign-in page likewise (`official-web-app/app/sign-in/page.tsx:22`).

## Goals

- `/terms` says in plain words: for people, by hand, in a browser; no bots, scripts or scraping; no interface for other programs; who wants one runs their own copy.
- A player meets the terms before they sign in.
- `/robots.txt` asks all crawlers to stay away.

## Non-goals

- Nothing is enforced that is not enforced today: no new firewall rule, no blocking by the name a program gives itself, no token, no captcha.
- No record of who agreed, and no box to tick.
- No terms for copies: whoever runs one sets their own rules.

## Design

**The page.** `/terms` is made like `/privacy`: static text in `TextPage` and `Card`, drawn from the settings alone. It asks neither Supabase nor the database, and `proxy.ts` renews no sign-in for it. `readSettings().address === SITE` chooses between the official text and a short one for a copy.

**What each claim rests on**

| Claim | Ground |
|---|---|
| We limit how often an address may ask | The firewall's rule `Reader files` (`official-web-app/scripts/site/firewall.ts`), which covers the reader's files alone. So the page says "for some of what this site gives out" |
| We may block an address | Vercel's firewall can block one. The operator does it by hand |
| We may close an account | No command of ours does it. `scripts/site/closed.ts` and `user.ts` are about the database's own rights and user, not about players. The operator can delete or ban a user at Supabase, and the app takes `user_banned` as the end of a sign-in (`official-web-app/shared/sign-in.ts:33`). `docs/official-site.md` says how |
| Earlier versions are public | The text is in the repository, as the privacy notice's |

**Where people see it.** One line before the sign-in button; the foot of `Gate`; the profile, beside "What we keep about you"; the privacy notice.
On a copy, the sign-in line says that whoever runs the site sets the terms, since LeafPeek's makers' terms do not hold there.

**`/robots.txt`** is a route of the app, not a file in `public/`, so that it gets the same headers and policy as every other address, in Docker as at Vercel. It is the same text for the official site and for a copy.

**Bringing a version online** asks the new version for `/terms` and `/robots.txt` too, and stops when one is wrong (`scripts/site/ask.ts`).

## Acceptance criteria

1. With `LEAFPEEK_ADDRESS` as the official site, `/terms` answers 200 with the five headings, the contact from the settings and a link to the repository.
2. With any other address it says that whoever runs the copy sets the rules, with their contact, and none of the official rules.
3. `/terms` and `/robots.txt` answer 200 within 2 seconds while Supabase does not answer or refuses connections, set no cookie, and ask Supabase nothing.
4. `/robots.txt` is `text/plain` and holds `User-agent: *`, `Disallow: /`, and comments that name `/terms` and the repository.
5. The sign-in page shows the line about the terms above the button. `Gate`'s foot, the profile and the privacy notice link to `/terms`.
6. `npm run site -- deploy` stops before the domain moves when `/terms` or `/robots.txt` is wrong (shown with the stand-in for `vercel`).
7. `npm test` and `npm run test:full` pass.

## Risks

- **A robots.txt is a request.** A program that ignores it is not stopped. The page promises no more.
- **Search engines leave too.** The site's pages will drop out of search results, or stand there without a description. The owner should know this.
- **The makers wrote the terms, not a lawyer.** The page says so.

## Added (2026-12-26)

What changed with the additions to the request. Where it differs from the text above, this counts.

**Design**

- **The text for programs** is the `<footer>` of `app/layout.tsx`, visible on every page of the official site. Hiding it was weighed and turned down: some agents would lose it too, and it could look like a trick.
- **`/robots.txt` differs** between the official site, which allows exactly four addresses, and a copy, which allows none and names no terms.
- **`app/terms/official.tsx` and `app/privacy/official.tsx`** hold the official texts, drawn by `app/Agreement.tsx`. The notice's words did not change.

**Acceptance criteria**

- Criterion 1: the terms have six parts, and also say what programs may read.
- Criterion 4 becomes: the official `/robots.txt` has the lines `Allow: /terms$`, `/privacy$`, `/llms.txt$`, `/robots.txt$` and `Disallow: /`. A copy's has `Disallow: /` alone.
- Criterion 5: the sign-in page names the terms and how long one stays signed in, and does not say that anybody agrees.
- 8. The text for programs is in the server's HTML of each page of the official site, and on no page of a copy.
- 9. `/llms.txt` answers 200 with the same text and links to both agreements on the official site, and 404 on a copy.
- 10. Bringing a version online stops when `/llms.txt` is wrong too.
