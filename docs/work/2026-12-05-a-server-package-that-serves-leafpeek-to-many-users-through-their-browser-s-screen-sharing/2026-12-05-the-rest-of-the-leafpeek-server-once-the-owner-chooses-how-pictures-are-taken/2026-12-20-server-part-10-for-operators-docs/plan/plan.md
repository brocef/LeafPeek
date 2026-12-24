# Plan: the privacy notice, and the licences of what the site gives out

Paths are in `official-web-app/`, unless they begin with `docs/`, `tools/` or `tests/`. No package is added. Every new test is seen failing first.

- **Two parts, each merged and put online by itself.** Steps 1 to 5 are the notice; it does not wait for the licences, steps 6 to 8.
- **Before the notice goes online** the owner has an address for questions (spec, section 7). Building needs none.
- After each step `npm test` passes; at the end of each part `npm run test:full` once.

# Part 1: the notice

## Step 1: the setting (criterion 3, first half)

- **`shared/settings.ts`:** `contact` in `Settings`, from `LEAFPEEK_CONTACT`: undefined when it is missing or empty; else an e-mail address or an `https://` address. Anything else is a problem with a sentence, like the others.
- **`compose.app.yaml`:** `LEAFPEEK_CONTACT: ${LEAFPEEK_CONTACT:-}` among the server's settings. **`.env.example`, `settings/env.production.local`, `settings/env.site.local`:** its entry, empty.
- **Tests:** `test/plain/settings.test.ts`, with addresses at `example.org`; `test/plain/example.test.ts` then asks for the entry by itself.

## Step 2: the page (criteria 1, 2)

- **`app/privacy/Notice.tsx`** (new): the text, as `Notice({ official, contact })`, for the code of that day. The day of the last change and "a week" are constants at its top. `spec/notice.md` has the passages for "saving" and "deleting".
- **`app/privacy/page.tsx`** (new): reads the settings; `official` is whether the app's address is `SITE`. It never calls `whoAsks`. Like every page it is drawn for each request, since the policy's text is another one each time.
- **`app/TextPage.tsx`** (new): the frame of a page that is read, wider than `Gate`; its few styles in `app/site.css`, with the look's own sizes and colours.
- **`proxy.ts`:** `/privacy` in `NOT_RENEWED`. **`test/database/attack.test.ts`** and **`test/plain/policy.test.ts`** hold lists that it joins.
- **Tests:** `test/database/privacy.test.ts` (new): without a cookie, with one, with a pass that has run out, and with an address of Supabase where nothing listens: 200, no cookie, and the made-up Supabase counts no question. Both forms of the text. `test/browser/pages.test.ts`: the page at the width of a phone does not scroll sideways.

## Step 3: the ways to it, and the account number (criteria 4, 5)

- **`app/Gate.tsx`:** a foot with the link. **`app/sign-in/page.tsx`:** the sentence in its place.
- **Before the notice goes online, the profile's part must be there too:** the notice tells players to give the number that stands in the profile.
- **`app/(player)/Profile.tsx`:** "Account number" in the card "Account", and a link "Privacy" with `target="_blank"`. The page may not use `next/link` (`test/plain/imports.test.ts`), so it is a plain one.
- **Tests:** `test/plain/pages.test.ts`, `test/browser/share.test.ts`: the link opens another tab and the share goes on.

## Step 4: the official site's address, and the guards (criteria 3, 6, 8)

- **`scripts/site/prepare.ts`:** asks for the address, visibly; Enter alone leaves the one that Vercel has. It writes it into `.env.site.local` and hands it to Vercel without `--sensitive`, since the page shows it. `hasSetting` moves to `scripts/site/tools.ts`.
- **`scripts/site/deploy.ts`:** among the first looks, `LEAFPEEK_CONTACT` must be there for Production; else it stops and names `prepare`. **`scripts/site/ask.ts`:** the new version's `/privacy` must name whom to write to.
- **`test/plain/kept.test.ts`** (new): the files of `app/`, `shared/` and `node_modules/@leafpeek/web/` that name `localStorage`, `sessionStorage`, `indexedDB`, `document.cookie`, `cookieStore` or `caches`, against a list with what each keeps. Then the tables of `public` after all migrations' text, against `migrations`. The failure says: "Look at `/privacy` first (app/privacy/Notice.tsx)."
- **`test/database/kept.test.ts`** (new): signs in twice and leaves a third sign-in after Discord, as was tried for the spec. The columns of every table in whose rows the account's id, the Discord id, a name or a session's id stands, and that are not empty, equal a list. Signing out takes the session's rows away. The made-up Discord hands over a second pass, as the real one does. It also proves that no e-mail address is among them.
- **`compose.dev.yaml`:** `GOTRUE_AUDIT_LOG_DISABLE_POSTGRES: "true"`, as in Docker and on the official site, so that the list is the real one.
- **Tests:** `test/plain/prepare.test.ts`, `test/two-builds/deploy.test.ts`: without the setting nothing is built.

## Step 5: Documentation Sync, part 1

- **`docs/official-site.md`:** the notice is there; what to do when a player asks what is kept, or to be deleted (Supabase > Authentication > Users, by the account number); before a change of plan or switch, look at `/privacy`; the setting in the table of the setup.
- **`docs/design.md`:** a short section "The privacy notice": who draws it, the two texts, the guards. "Signing in": what Supabase keeps, by the spec's section 1, broken-off sign-ins too. **`README.md`:** the setting for a copy.
- **`docs/release-notes/upcoming/2026-12-20-server-part-10-for-operators-docs.md`** [User-Visible], under "New".
- **Capability** `official-web-app/privacy-notice`, by the skill `tcw:capabilities-create`. The other entries of `tcw work docs` do not fire.

# Part 2: the licences

## Step 6: the texts go out with the reader (criterion 7)

- **`tools/reader-licences/`** (new): one text file for each part of `tools/reader-packages.json` whose text is in none of the packages, taken from the source at the version that the list names. The list itself does not change, so no dependency does.
- **`tools/build_reader.py`:** `licences.txt`: each part's name, version and licence, then its text, from the packages (`*.dist-info`) or the folder. A part without a text stops the command, but for those in the public domain.
- **`shared/reader-files.ts`** and **`Caddyfile`:** the type of `.txt`, where it is missing.
- **Tests:** `tests/test_build_reader.py`: a part without a text stops it; the texts of FFmpeg, Pyodide and Python are in. Then `tests/test_reader_in_browser.py`, which must run and not be skipped (`-rs`).

## Step 7: the page (criteria 1, 7)

- **`app/licences/page.tsx`** (new): the fixed text of the spec's section 6, and the texts of React and Next.js from **`app/licences/web.ts`** (new). **`app/licences/Parts.tsx`** (new, runs in the browser): asks for `packages.json` of `readerVersion()`, and draws the table and the link to `licences.txt`. When it does not come, the two links stand there alone.
- **Links** from `/privacy` and the profile.
- **Tests:** `test/plain/licences.test.ts` (new): the texts equal those in `node_modules/{react,react-dom,scheduler,next}`. `test/browser/pages.test.ts`: each part of a made-up list is named.

- **`proxy.ts`:** `/licences` in `NOT_RENEWED`, and in the two lists of step 2.

## Step 8: Documentation Sync, part 2

- **`docs/browser-reader.md`:** where the texts are, and "Taking a new version" gets the step for them. **`docs/design.md`**, the release note, the capability `official-web-app/licences`.

# Verification

- **By the owner:** the QA plan. **Only on the real site:** that the message to the address arrives, and that a player's request for deletion can be carried out by hand.
- **Not checked by tests:** what Vercel and Supabase write into their logs. It is taken from their documentation and Supabase's source.
- `npm test`, `npm run test:full`, `tests/test_official_web_app_apart.py`, `tests/test_build_reader.py`, `check-rules`, `tcw validate`.
