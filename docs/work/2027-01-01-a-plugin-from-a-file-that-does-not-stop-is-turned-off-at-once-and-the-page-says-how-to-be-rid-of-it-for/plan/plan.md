# Plan: a plugin from a file that does not answer is turned off at once

The [spec](../spec/spec.md) says what and why. "S3" means section 3 of its design, "C4" its criterion 4.

## Order

| Step | What | Criteria |
|---|---|---|
| 1 | Two tests that hold what is so today: a sleep counts for nothing | C8, C9 |
| 2 | The rule, the words and the 45 seconds | C1 to C7, C10, C11 |
| 3 | Documents and records | C12 |

One agent, one branch, one merge. Step 1 comes first, since step 2 rests on it. All tests pass after each step.

## 1. A sleep counts for nothing

**Changed:** tests alone.

- `web/library/test/reader/watch.test.ts`: one that always answers, with a look 8 hours late (`look(8 * 3_600_000)`). Its `lived` does not grow with that look, and grows by one with the next on time. The same with 20 late looks in a row.
- `rust/web/src/shut_in/tests.rs`: `guard_answers(1, 9)`, then `later(8.0 * 3600.0)` and a step: nothing ends. Then it draws, owes the next answer over nine more, and still nothing ends. The tenth ends it.

**Proof:** both pass on the code of today. Planted: `LATE` in `watch.ts` set to `Infinity`; in `shut_in.rs`, `stuck` by the time since `last_answer` in place of `left_out`. One test fails for each.

## 2. The rule, the words and the 45 seconds

### The rule: `rust/host/src/plugins/blame.rs`

- `Why::Hangs`: it is from a file, and did not answer.
- In `judge`, for one from a file: `End::Hangs` gives `Then::Off(Why::Hangs)`. The line stands after those for `DidNotStart` and `OthersEnded`, and before `counted`.
- The comment at `REST` is written anew by S5. `REST` stays 45.

### The words: `rust/host/src/plugins/running.rs`

- A constant `MAY_GO_ON`: "Your browser may go on working on it until all tabs with LeafPeek are closed. Loading the page anew is not enough."
- In `over`: `Off(Why::Hangs)` gives "{title} did not answer, and was turned off. " and `MAY_GO_ON`, with `FOR_GOOD` for the log. `Off(Why::NotInTime)` gives `NOT_OPENED`, and for `Whose::File` a space and `MAY_GO_ON` behind it.
- There too: `rests_until` is set for `Why::Often`, `Why::Hangs` and `Why::NotInTime`. The comment above it says so.
- Nothing else is needed. `was_stopped` keeps the reason, `put_back_failed` makes the notice, and the pages show both.

### Tests

- **`rust/host/tests/blame.rs`:**
  - new: a hang of one from a file is `Off(Hangs)` at the first time, also after two `Sent`, and a `Sent` after the player's new start counts from 1;
  - `a_plugin_from_a_file_waits_45_seconds_…` keeps `Sent` and `Itself`; its second half uses `Sent` in place of `Hangs`.
- **`rust/web/src/shut_in/tests/loaded.rs`:**
  - new: ten answers of the guard, then C3; `reloaded`, then C4;
  - new: the same for `OWN`, with the place given back, the notice and `why_kept` (C5);
  - new: after a hang, and after the third `NotInTime`, a start by the player gives no start and `RESTS`, none after 44 seconds, and one after 45 (C7);
  - the two tests with "opened in time" get the longer words (C6).
- **`rust/web/src/shut_in/tests/slow_start.rs`:** `one_from_a_file_stays_off_after_the_third_time_…` gets the longer words. The one for LeafPeek's own stays as it is (C6).
- **`web/library/test/pages/plugin-page.test.tsx` and `load-plugin.test.tsx`:** the sentence is whole on the plugin's page and in "Manage plugins", with the title in marks.
- **`tests/browser/plugin-goes-wrong.test.mjs`** (C10): in `FAILS_AT`, `own_b` gets 1 end and the new words. Its loop stays `for (;;)`. The test waits for the view, as today, and puts LeafPeek's clock forward only for `own_c`.

**Proof:** `cargo dev test leafpeek-host`, `cargo dev test leafpeek-web`, the two page tests, and the one browser test through the lock.

**Planted faults,** each to be seen by a test: the hang counted as before; the rule also for LeafPeek's own; the words left out of `NotInTime`; the words also for LeafPeek's own; no `rests_until` after a hang, and after `NotInTime`.

**Built files:** none should change, since only Rust and tests do. `rust/dev/tests/repository/built.rs` shows it.

## 3. Documents and records

### Documentation Sync

| Document | Trigger | What |
|---|---|---|
| `docs/browser-reader.md` | spec S7 | "What this does not stop": the long calls, measured on 1 January 2027, and what ends them. "Plugins from files": what the 45 seconds are for. "When a plugin goes wrong": the table's row for a hang, the words, why a sleep does not count, and the row "Any other end". "A plugin with a database …": the longer words |
| `docs/design.md`, 16.3 | Design-Decision | the line "One from a file waits 45 seconds …" by S1 and S5, dated |
| `docs/plugins.md`, "When something goes wrong" | Public-Plugin-API | one that gives no drawing for 10 seconds is off at once; one that sends too much comes back after 45 seconds and is off at the third end. So split long work into parts |
| `docs/privacy.md`, "What it can still do" | Privacy | it can keep the computer busy even after it was turned off or removed, until all tabs with LeafPeek are closed. It gets nothing to see by that |
| `docs/release-notes/upcoming/2027-01-01-a-plugin-from-a-file-that-does-not-stop-is-turned-off-at-once-and-the-page-says-how-to-be-rid-of-it-for.md` | User-Visible | `## Changed`, two sentences; `## For plugin authors`, one |

- **Not touched, since nothing of theirs changes:** README, `docs/for-developers.md`, `docs/displays.md` (no new field), `docs/bundled-plugins.md`, screenshots, CONTRIBUTING, AGENTS.md, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`, `docs/compatibility.md`.
- **Dated notes, the old text stays:** the plugin kit's spec, section 2 ("Using the processor after its end") and section 7 (the table's row on three ends, and "A plugin from a file"); the database's spec, section 7 ("What still slips through"). Another agent may be at work in the database's spec: look at `main` first.
- **The privacy page's text for the official site** is not part of this. The site does not offer plugins from files.

### Records

- `docs/capabilities/plugins/load-from-file/description.md`: "ends three times in ten minutes" gets "does not answer" before it, and one sentence says what may go on and what ends it.
- `docs/capabilities/host/isolation/description.md`: one from a file that hangs stays off until I start it again.
- By `tcw capabilities procedure create`; then `tcw validate`.

**Proof:** C12's `grep` in `docs/` and `rust/`, then reading each place of S7.

## Before the merge

- `cargo fmt --all --check`, clippy, `check-rules`, and `cargo build -p leafpeek-web --target wasm32-unknown-unknown`.
- Once, through the lock: `cargo dev test`, `npm test`, `npm run test:browser`. The same on the Windows PC.
- After the browser run, no program of its browser is left (`ps`). A look by hand, and only at what the run started.

## Verification

What no test shows:

- **The words, read by a person** on "Manage plugins" and on the plugin's page (QA plan).
- **A real sleep of a real laptop.** The tests set the clock. The QA plan has one try with a lid that is closed.
- **That closing the tabs ends the work** was measured on 1 January 2027, and is not measured again.
