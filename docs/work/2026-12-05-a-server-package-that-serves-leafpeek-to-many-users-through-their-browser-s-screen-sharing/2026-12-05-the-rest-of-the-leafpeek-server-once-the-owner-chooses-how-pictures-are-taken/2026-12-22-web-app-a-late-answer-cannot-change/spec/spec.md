# Spec: a late answer cannot change another account's cookie

Written on 2026-12-23, against `main` at `b70bc367`, and changed the same day after its review. "App" is `official-web-app/`. File names below are inside it.

## Capability changes

| | Capability | What it says |
|---|---|---|
| changed | `official-web-app/sign-in` | When somebody else signs in in the same browser, a renewal, sign-out or deletion for the player before cannot change that sign-in. A sign-in lasts until signing out, or for about 400 days. |

## Problem

**The sign-in stands in cookies with fixed names** (`PREFIX`, `shared/sign-in.ts:12`), the same for every account. An answer sets or clears them by name, and the browser does so as soon as the answer arrives, whoever is signed in by then.

These answers change the cookies of a sign-in:

| Answer | Where |
|---|---|
| **A renewal,** once an hour, with any page or address | `renew` (`shared/sign-in.ts:207`), `proxy.ts:26` |
| **"Sign out"** | `signOut` (`:222`) |
| **The deletion of an account** | `deleteAccount` (`:244`) |
| **The end of a new sign-in** | `finishSignIn` (`:138`), `signInByName` (`:156`) |

If Ann asked and Bob signs in before the answer is there, her answer puts her cookies over his, or clears them. The page does what it can: it gives up a question when another tab signs in or out (`app/(player)/follow-news.ts`). That does not reach an answer that is
arriving already, and a sign-out is no question that a page could give up.

**So for a moment the browser can be in the wrong account.** The open page notices with its next news, but the next page that is opened is drawn for whoever the cookies name.

## Goals

1. No renewal, sign-out or deletion that was asked for before a sign-in ends can change that sign-in. **The one exception:** the end of an earlier sign-in that arrives late still counts, since it is a new sign-in too (Non-goals).
2. Whoever is signed in when this goes online stays signed in.
3. Nothing of an earlier sign-in stays in the browser for longer than the next visit.

## Non-goals

| Left out | Why |
|---|---|
| Two new sign-ins, of which one arrives late | Both are new, and nobody can say which one was meant. The browser keeps the one that arrives last, whole and not mixed |
| Several accounts side by side in one browser | One at a time, as now |
| A sign-out while Supabase does not answer | It ends the sign-in in this browser alone, as now, and a renewal that was under way can bring that same account back |
| What the open page does | `follow-news.ts` stays as it is |

## Design

### 1. In short

**Each sign-in gets cookies with names of its own,** made of a random text. One more cookie says which sign-in counts. **Only the end of a sign-in ever writes that one,** and nothing clears it.

| Cookie | Holds | Who sets it | Who clears it |
|---|---|---|---|
| `__Host-leafpeek-now1` | the random text of the sign-in that counts | the end of a sign-in | nobody; it runs out after 400 days |
| `__Host-leafpeek-in1-<text>`, and with `.0`, `.1` … when it is long | what `__Host-leafpeek` holds today | the end of that sign-in, and its renewals | its sign-out or its deletion; and any answer to a request that brought it although it no longer counts |

The `1` is the number of these names (section 3). Below, `-now` and `-in-` stand for the names with their number.

**Why a late answer does no harm:** Ann's answer knows only the names of her sign-in. Whether it sets or clears them, `-now` names Bob's.

### 2. What the server does with a request

- **It reads `-now` and takes the cookies of that name.** All others of the kind count for nothing. If there are none of that name, nobody is signed in.
- **Those that count for nothing are cleared** with the answer. Their text is never used again, so clearing them late harms nobody, as long as `-now` never stands behind the cookies that it names. Hence the next point. `/health`, `/privacy` and the end of a sign-in go past `renew`; the last one clears them itself.
- **`-now` counts only when it has the form of such a text:** 32 characters, 0 to 9 and a to f.
- **A new sign-in takes a new text,** also when the same player signs in once more. `-now` and the sign-in's cookies come in one answer, **and `-now` is the first of them.** A browser takes them one after the other, and a request can leave in between. Were `-now` the last, that request would bring the new cookies as left over, and its answer would clear them. An attempt that failed changes neither.
- **A sign-out and a deletion clear a sign-in only when it could be read whole.** Else a request that left in between, with half of the new cookies, would clear them.
- **A page behind a renewal gets `-now` too,** together with the cookies that count. Else it would find nobody.
- **The cookies of attempts under way** (`…-code-verifier`) are left alone by renewals, sign-outs and deletions. The end of a sign-in that went well clears them all, by the form of their names.
    - **Known, and left so:** the names of attempts are the same for all. So the late answer to one player's "Sign in" can replace the next player's attempt, who then has to start again at Discord. Nobody gets into another's account.
- **Supabase's library keeps its own names.** `open` (`:65`) translates between them and those in the browser, and is the only place that knows both.

### 3. Those who are signed in already

**Without `-now` the old name `__Host-leafpeek` counts,** also for its renewals. So nobody has to sign in again. With the first new sign-in in that browser it counts for nothing, and is cleared.

A late answer can still change an old sign-in as long as it is the one that counts, and never a new one.

**Going back to the version before** signs out everybody who signed in with the new one, since it does not know the new names. They sign in again.

**Going forward again after that needs another number in the names.** The old `-now1` is still in the browser, beside a sign-in that the version before has made under the old name. It would then count, and open the account of whoever was signed in earlier. So the number is raised first (`-now2`, `-in2-`).
Names with another number are left over, and are cleared. `docs/official-site.md` says so where it speaks of going back.

### 4. What changes for the player

| | Today | Then |
|---|---|---|
| **After signing out** | no cookie of ours is left | `-now` is left. It holds a random text, which leads to nothing and names nobody. So are the cookies of a sign-in that was begun and not ended, until the next one ends well |
| **How long a sign-in lasts** | until signing out, or 400 days after the last visit | until signing out, or 400 days after signing in |

**Why `-now` is not cleared at the sign-out:** that is the very answer that can come late, and it would clear the newer one.
**Why it is not renewed:** a late renewal would put the old text back. The browsers' own limit is 400 days.

The privacy notice says both today in other words ("They go from this browser when you sign out, or about 400 days after your last visit"), and has to be changed with it.

### 5. Looked at and rejected

| | Why not |
|---|---|
| **The time of the sign-in in the name, and the newest counts.** It needs no `-now` | Once Bob has signed out, a late answer to Ann would be the newest, and signs her in again |
| **`-now` alone, with one fixed name for the rest** | The late answer still overwrites or clears the rest |
| **A script that compares before it sets a cookie** | Scripts could then read the sign-in, which they must not |
| **A lock between the tabs,** so that nobody signs in while an answer is on its way | The end of a sign-in and a sign-out are pages that the browser loads by itself, and no script can hold them |
| **A session of our own in Postgres** | It would be a second sign-in beside Supabase's, against the owner's decision of 2026-12-23 that Supabase does as much as possible |

## Acceptance criteria

"Held back" means that the server has answered, and the test gives the answer to the browser only later (`front.holds`, `test/browser/front.ts:41`). Each is tried in a real browser with Supabase's own sign-in program.

1. Ann's answer is held back, Bob signs in, and then it arrives. Afterwards the browser's `/` is drawn for Bob, and his next renewal works. So for each of: a renewal with `POST /news`, a renewal with a page, "Sign out", "Sign out everywhere", and the deletion of Ann's account.
2. As 1, with the renewal of `POST /news`, but Bob signs out before Ann's answer arrives. Afterwards nobody is signed in.
3. After the next answer with a page, no cookie of Ann's sign-in is left in the browser.
4. Ann's "Sign out" is held back while Bob is at Discord. His sign-in ends well.
5. A browser with the cookies of today's version, as one and in pieces (`.0`, `.1`), stays signed in, is renewed, and can sign out. After a new sign-in the old ones are gone.
6. After signing out, `-now` alone is left, and the cookies of an attempt that was under way. `-now` is not the text of any other sign-in, and with it alone nobody is signed in.
7. A `-now` that is empty, too long, or holds other characters counts as none. No answer repeats it, and none clears it, since that answer could come late.
8. A sign-in that fails leaves the one before as it was.
9. A request with two whole sign-ins, as they stand in the browser, is answered by the built app, and its cookies are smaller than 12 KB. Node refuses a request whose headers are over 16 KB. *(Measured: 9.0 KB, with names of 32 of the longest letters.) Vercel allows [32 KB for one header](https://vercel.com/docs/errors/REQUEST_HEADER_TOO_LARGE), and all cookies are one.*
10. The end of a sign-in sets `-now` before every other cookie. With Bob's `-now` and only a part of his cookies, no renewal, sign-out or deletion clears any of them.
11. A `-now` and cookies with another number count for nothing and are cleared, and the sign-in under the old name beside them counts.
12. `/privacy` says what stands in section 4. `npm test`, `npm run test:full` and `tcw validate` pass.

**Tried with the code before,** on 2026-12-23: criterion 1 fails for each of the five answers, and so does criterion 2. Criterion 4 holds there too, since Bob's cookies for the attempt have other names than those that Ann's request brought.

## Risks

| Risk | What is done |
|---|---|
| **The library reads or writes a name that `open` does not translate** | A test fails when any answer sets a cookie that has neither of the new forms, nor one of the library's three names for an attempt (`…-flow-<id>-code-verifier`, `…-flows-code-verifier`, `…-code-verifier`) |
| **A sign-out of the library's removes every attempt** (`removeAllPKCEVerifiers`), and the end of a sign-in reads the fixed name `…-code-verifier` alone, since we hand over no id of the attempt | `open` passes none of these removals on, but for the end of a sign-in that went well. Criterion 4 |
| **More cookies make requests larger** | Criterion 9. More than one leftover needs more than one late answer |
| **An update while a sign-in is under way** | Its cookies for the attempt keep their names, so it ends well with either version |

## The sweep

Looked for in the whole repository: `set-cookie`, `serializeCookieHeader` and `cookies()`. Cookies are set in the app alone, and there only by what the table under "Problem" names, and by the start of a sign-in (`startSignIn`, `:111`), which changes none of a sign-in.
