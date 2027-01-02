# Plan: the Progression Tracker's time runs only while the player fights

The [spec](../spec/spec.md) says what and why. "The book" is `rust/books/tracker-played.jsonl.gz`, version 0.3's answers, of which no line is ever changed.

Before the first step: `npm ci` at the top of the worktree. After each step all tests pass, and nothing but what the step names changes for a player.

| Step | What | A player notices |
|---|---|---|
| 1 | The 12 runs with the switch off, as the plugin answers today | nothing |
| 2 | What is a sign of fighting | nothing |
| 3 | The rule, the switch and the two states | yes |
| 4 | The labels per fighting hour | yes |
| 5 | Documents, capability, pictures, task | – |
| 6 | The recordings through the plugin | – |

Step 3 is the riskiest and stands alone. Steps 3 to 5 go into `main` together.

## Steps

### 1. The 12 runs with the switch off

- **Why first:** only today's plugin can say what these runs are without the old rule. After step 3 it is gone.
- **New:** `plugins/test/tracker-not-away.jsonl.gz`, a book in the same form (a first line with the numbers of runs and messages, answers as changes of the one before). It holds the 12 runs of the book in which the old rule shows, 4,464 messages: the three "started without a picture …", `test_minimised_time_does_not_count`, `test_the_sum_is_the_least_unless_every_count_is_checked_and_every_tab_was_seen_whole[events first]`, "an evening with every kind of event", "an evening in a web page at scale 2", and "a long evening by chance" 1, 2, 3, 4 and 6. Their messages are the book's, with `pause_when_away` false wherever a message has settings. Answers, files and log lines are today's. A scratch program writes it once; it is not committed.
- **Changed:**
  - `plugins/test/trackers-book.ts`: reads the small book too. Hands out both with the switch off.
  - `plugins/test/books.test.ts`: plays the book with the switch off, without these 12 runs, and the small book after it. 479 and 12 runs, 15,280 and 4,464 messages. A test fails when one of the 12 answers as the old book does, since it is then not needed.
- **Proof:** the tests of `plugins/`, with the plugin unchanged, by its sources and by the built file.

### 2. What is a sign of fighting

- **New:**
  - `plugins/progression_tracker/fighting.ts`: `interface Sign { at; from; readAt; words: "EXP" | "MP" | "HP" }` and `class Fighting` with `see(state): Sign | null` and `hear(event): Sign | null`, as the spec's sections 1, 7 and 11 say. It keeps the last HP and MP, and of the EXP the last reading and the last one before its value changed. `stint_started` forgets all. It knows the 5 and the 90 seconds, and neither the 20, a clock nor a session.
  - `plugins/test/progression-tracker-fighting.test.ts`.
- **Tests first:** each of the three signs. EXP and MP in one picture, the state first and the event first. What is no sign (criterion 2). EXP unread for 5, 60, 90 and 91 s and then higher (criterion 10). A level-up, a death, another character, HP and MP across a time without values (criterion 11). A gain that is told late, after more states.
- **Proof:** the new tests. The plugin does not use the file yet.

### 3. The rule, the switch and the two states

One commit: the rule without the words would tell a fighting player that they seem to be away.

- **Changed, in `plugins/progression_tracker/`:**
  - `plugin.yaml`: `only_while_fighting` in place of both settings, with the spec's words. `exp_received` and `item_not_in_table` leave `events`, since only the old rule heard them. `index.ts`: the same in `EVENTS`.
  - `session.ts`: `HOLDS = 20` and `WORTH_A_LINE = 10`. `Fighting` in place of `Presence`. `leftOut` has "idle" in place of "away", open from `resume` or the last sign on; a sign cancels or ends it and begins it anew. `resume` is told whether the switch is on. `watch(state, isOn)` also turns the rule on and off in a session. A sign from before Resume, after Pause or not newer than the last is none, and `from` is never before Resume. A new `Fighting` at Resume, at switch-on and when the game is back. "idle" stays open through a pause. What came while the clock stood is kept apart from the rates and the average. `waits(now)`: no sign since Resume, or the last one more than 20 s ago. `clicked` goes. The log line.
  - `kept.ts`: the fields `time`, `exp_apart` and `mesos_apart`.
  - `tracker.ts`: `#awayAfter` becomes `#onlyFighting`, also in `Click` and for the states that wait in `#later`. The save at the beginning of a wait goes, and `#clicked` with its calls. The five minutes of the request stand still in a wait.
  - `panel.ts`: the row with the status says "waiting for a fight"; `waiting` and its line go. `card.ts`: the same words in the first row, no line for it in the last; `of` goes by the pause and the time without the game, in place of `leftOut.since` (the review's finding: by the status alone the book's "evening 10" would differ).
  - `plugins/built/progression_tracker.js` by `npm run build:plugins`, and `leafpeek/host/web/app/` by `npm run build:app`.
- **Changed tests of the plugin:**
  - `plugins/test/trackers-book.ts`: in both books the settings become `only_while_fighting: false`.
  - `plugins/test/trackers-files.ts`: the same in its `hello`, so that the tests of files stay as they are.
  - `plugins/test/progression-tracker-files.test.ts`: the crash while the session waits, with signs 10 s apart.
  - `plugins/test/progression-tracker-waiting.test.ts`: the switch in place of the minutes, in the evenings by chance and in the cases for settings that change while a click waits.
  - `plugins/test/progression-tracker.test.ts`: the tests on being away go, with the one on the request while away, which criterion 17 takes the place of. Those on a player's shop keep what they say of the inventory.
- **New tests first,** in `plugins/test/progression-tracker-time.test.ts`: criteria 1 to 14 and 17. Criterion 6 is 200 evenings by chance with a fixed beginning. It compares with sums that the test makes itself. Each of the owner's two requirements has a test named after it: "the time goes on by itself once fighting begins again" and "a session paused with the button waits for the button".
- **Changed elsewhere:**
  - `tests/data/overview-cards.json`: "the player is away" becomes "waits for a fight", with 12 h 24 min, and one that waits and asks for the inventory. `tests/browser/overview.test.mjs` measures them (criterion 15).
  - `tests/reader_page/progression-tracker.js` and `tests/browser/progression-tracker-in-a-page.test.mjs`: after Resume the session of 0.4.0 `waits`. In place of the minutes: the new switch is on, no notice, and the file of settings still has what it had.
  - `rust/leafpeek/tests/old_folder.rs`, lines 151 and 221: the same under `leafpeek run`. That an old setting holds stays shown by the Market Analyzer's `lookback_days`. The folder in `tests/from_0_4_0/` is not changed; its README names the setting as one that is no more.
  - The same test for a folder of 0.3.0: LeafPeek writes the Tracker's settings file anew, since it lacks the new setting. The test holds that every value in it stays, also of the two settings that are no more.
  - `rust/web/src/page.rs`, line 810: sets `only_while_fighting`.
- **Planted faults,** each must be noticed: 20 seconds as "at least"; the first sign after Resume counts the time since Resume; the button's pause ended by a sign; `from` not used; `from` used for a usual gap; no bound of 90 s; HP left out; HP and MP kept over a pause; mesos of a wait in the rates; an older sign taken; the card's numbers made anew at each sign; the switch read late for a state that waited.
- **Proof:** `npm test`, `npm run test:browser`, `cargo dev test` in `rust/`, one after the other.

### 4. The labels per fighting hour

- **Changed:** `panel.ts` and `card.ts`: the labels of the spec's section 4, by the switch. `tests/data/overview-cards.json`: the same. Built again as in step 3.
- **Tests first:** criterion 8, in `progression-tracker-time.test.ts`. The books hold the labels with the switch off.
- **Proof:** `npm test`, and `tests/browser/overview.test.mjs` for the width of the longer labels. If "Mesos per fighting hour" does not fit a narrow card, it breaks to a second line in all four figures' room, and the card's height is measured anew; the words stay. (It did, 700 wide with letters 3% further apart. Below 800 the card now keeps 32 pixels more free: `web/library/src/styles.css`, so `leafpeek/host/web/app/` is built anew.)

### 5. Documents, capability, pictures, task

See "Documentation Sync". Also:

- **`docs/capabilities/plugins/progression-tracker/`:** description and gaps, as the spec's first section says.
- **`tasks/`:** a collection task for a fight with a boss, normal attacks only, 3 minutes or more; and for hunting alone for 10 minutes on a map with few monsters. In the form of `docs/recordings.md`, "Collection tasks". `win-player-away.yaml` goes: it asks the owner for an absence longer than the two minutes, which are no more, and has no result yet.
- **Proof:** `tcw validate`, and the tests of documents in `cargo dev test`.

### 6. The recordings through the plugin

- **On this PC alone,** nothing of it is committed but the numbers. The values that were read from the five hunting recordings (kept beside the measurements) are played through the built plugin.
- **Done when** criterion 16 holds. The numbers go into `implement/round-1.md`.

## Documentation Sync

| Document | What changes |
|---|---|
| `docs/bundled-plugins.md` [Bundled-Plugins] | "While you are away" becomes "Only while you fight": the signs, 20 seconds, the two states, per fighting hour, time to the next level, the boss without MP and the switch. The sentence on the pages of a shop goes |
| `docs/release-notes/upcoming/2027-01-02-the-progression-tracker-starts-its-time-at-the-first-exp-gain-and-pauses-after-10-seconds-without-one.md` [User-Visible] | New. Numbers per hour are higher than before and why; both old settings are gone, also for who had turned the pause off |
| `docs/design.md` [Design-Decision] | "Presence" and "Stretches" (lines 2081 to 2093): the tracker no longer uses `Presence`. The tracker's card (line 2680). A paragraph with the rule, the 20 seconds and what was turned down. The line on the pages of a shop (2620) |
| `docs/compatibility.md` [Compatibility] | The three rows "wait while the player is away" become "time only while you fight": untested in play, with what the recordings showed |
| `docs/screenshots/` and `README.md` [Screenshots] | Nothing for now. `overview.png` and `overlay-tracker.png` show the old words, and `cargo dev readme-pictures` no longer makes them (`STAY` in `rust/dev/src/making/readme/mod.rs`): a picture made by that program would lack the Tracker. Their texts in `README.md` say what the pictures show, so they stay too |
| `README.md` [Public-API] | Line 302: the time runs while you fight |
| `docs/plugins.md` [Public-Plugin-API] | Nothing: the kit stays as it is |
| `docs/privacy.md` [Privacy] | Nothing: the log line has no name and no value, as the one before |

## Verification

What no test here can show, for qa in the game:

- Whether the standing and catching up of the clock looks right during a real hunt.
- Whether 20 seconds are right: the log lines of some evenings.
- A boss with MP, and one without, with the switch on and off.
- A browser whose page is hidden while the player hunts.

## Criteria and steps

| Criterion | Step |
|---|---|
| 1–7, 9, 11–14, 17 | 3 |
| 2, 10 | 2, and through the session in 3 |
| 8 | 4, its rates in 3 |
| 12, the books | 1 and 3 |
| 15 | 3 and 4 |
| 16 | 6 |
