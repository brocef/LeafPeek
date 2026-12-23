# Review of the spec and plan, round 1 (22 December 2026)

One skeptical reviewer, with trials. Nothing blocked. All ten findings were accepted, and what they led to was tried again. Codex and the local model read the corrected spec.

| # | Finding | Decision | Change |
|---|---|---|---|
| 1 | A page can stay under the wrong name for days, renew another account's session and sign it out | accepted | Spec 3: the renewal names the account, both sign-out forms hold the page's mark, and a table goes through every request. Criterion 4. Tried: Bob stays signed in, and Ann's page then shows his name |
| 2 | A changed policy does not reach browsers for a year | accepted, by the first way | Spec 5: `worker.js` has `no-cache`. Tried: a new policy comes with the next load, also with a 304. It does not reach a file kept as `immutable`, but nobody has one. Criterion 10 |
| 3 | Encoded slashes pass the proxy's rule and the policy | accepted, and made wider | Spec 5: the rule as reviewed looks only at addresses that begin with `/reader/`. `/%72eader/A/..%2f..%2fsession/renew` passed it and the policy, and `worker.js.b%72` gave the compressed file. So `%2f` and `%5c` are refused on the whole site, and under `/reader/` only plain addresses are let in |
| 4 | Step 5 can pass with broken tests | accepted | Plan: "steps 2 to 5" |
| 5 | The new route escapes the import rules | accepted | Plan, step 4: the folder is left out by its path |
| 6 | Changes of the server alone keep the version | accepted | Spec 4: the pages' headers and policy, and the reader's policy, count. Criterion 13 says what does not |
| 7 | A failed update counts as "started last" | accepted | Spec 6: the time is noted, and versions removed, after the migration. The disk now needs room for three versions |
| 8 | The sentence of a failed sign-out returns at a reload | accepted | Spec 1. Tried: it also came back with Back, so the page forgets it when the player goes to another page |
| 9 | Nothing guards against `next/link`, `next/navigation` or `import()` | accepted | Plan, step 2: a line in `imports.test.ts`, with `next/dynamic` too |
| 10 | "Two builds, same version" is checked once by hand | accepted | Plan, step 3: a test; a build takes 2 to 5 seconds |
| – | Two merges | accepted | Plan: after steps 3 and 6 |
| – | How the reader's files get into the image | decided | Spec 5: a build stage `reader`, empty here, which child 3 fills |

**What the reviewer had not checked**

- **WebSockets in the worker** are refused by the policy: the browser reports a breach of `connect-src`, and without a policy the same requests reached the server. Tried over `http` and `https`.
- **The lock while Postgres restarts** is lost, and two starts then work at once. In two of four trials the second took files away from the first; once only the comparison before the renaming found
  it. So a start compares what it copied, and asks for the lock again before the migration and before it removes anything.
