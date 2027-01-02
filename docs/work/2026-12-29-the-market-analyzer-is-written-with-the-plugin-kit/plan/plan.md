# Plan: the Market Analyzer moves to TypeScript

1 January 2027. What and why stand in [the-move.md](../spec/the-move.md) ("the move") and [spec.md](../spec/spec.md) ("the records"). [The lists for builders](../resources/2027-01-01-the-move-for-builders.md) ("the lists") have the details.

Steps 1, 2, 3, 4a, 4b, 5, 6a and 6b are written out. The others are outlines: each is written out here when the one before it is merged.

## Order

| Step | What | After | Beside |
|---|---|---|---|
| 1a | The kit's two gaps | – | 3 |
| 1b | The new books, and what plays them | 1a | 3 |
| 2 | The new tables, and the comparison | 1, 3 | 4a |
| 3 | A shop's list | starts at once, merged after 1 | 1 |
| 4a | Checks, and price groups | 3 | 2 |
| 4b | Hovers, and the item under the mouse | 4a | 5 |
| 5 | Visits, and looks without a name | 4a | 4b |
| 6a | The store writes | 2, 5 | – |
| 6b | The store is asked | 6a | – |
| 7 | Prices; **then the time is measured** | 4b, 6 | 8 |
| 8 | Summing up, and the change of an old store | 2, 6 | 7 |
| 9 | The page and the card | 7 | 10a, 10b |
| 10a | Beside a shop, and the panel | 4b, 7, the first commit of 9 | 9 |
| 10b | "To sell" and "Character Info" | 10a | 9 |
| 11 | The whole | 8, 9, 10b | – |
| 12 | The change-over | 11 | – |
| 13 | The Rust version goes | 12 | – |

Until step 12 no player gets anything of the new plugin. After each step all tests pass.

## For every step

- **Own worktree and branch.** `npm ci` there first, then `npm run build:kit` and `npm run build:store`. Cargo runs in that worktree's `rust/`.
- **Near tests while building.** One full run before the merge, of `cargo dev test` and `npm test`, each through `lockf -k /tmp/mac-heavy-tests.lock`. Its result is read in a step of its own.
- **The checks before a commit** are those of `CLAUDE.md`.
- **Windows:** the same full run there, before the merge.
- **A review** of the code against its Rust files, with Codex as the second reader.
- **The plugin uses the kit alone.** No import from `web/`, none from Node, no name of the browser.
- **Nobody changes a line of** `market.jsonl.gz`, `market-held`, `market-store`, `market-together` or `market-visits`. They are version 0.3's answers.
- **What is written into the item** (`implement/`): how many answers were compared, the seed of questions by chance, the ten planted faults with what noticed each, and every Rust test with its successor.

**Ten planted faults.** Each is put into the finished TypeScript, one at a time, and the step's tests run. One that nothing notices gets a test, or a written reason why nobody could see it. All are taken out again: `git diff` is empty at the end.

**Three things differ from the spec:**

1. **Each of steps 3, 4a, 4b and 7 writes its own questions by chance,** not step 1. Who has just read the Rust files knows which questions are hard. Rust is there until step 13. Where chance alone notices a fault, its shortest question becomes a case in `plugins/test/`, with its answer.
2. **The store's questions need no second clock.** Every time in `market-store` is the computer's. So no whole new book is written for it, but a small file with the answers that are others today.
3. **Step 2 comes after 3 too,** since it needs `spot-price.ts`.

## Step 1a: the kit's two gaps

**Read first:** `rust/kit-store/src/store.rs` (`open`), `rust/kit-store/tests/parts.rs`; `web/plugin-kit/src/book.ts`, `book-files.ts`, `stage.ts`, `databases-in-memory.ts`, `database-program.ts`; the form of a book in `rust/dev/src/played/mod.rs`.

### What is deleted is overwritten

- **Changed:** `rust/kit-store/src/store.rs`. In `open`, `pragma secure_delete = on` joins the kit's other pragmas. A plugin still may not set it.
- **Tests, before the change:** in `rust/kit-store/tests/parts.rs`, 500 rows with a name that stands nowhere else, one of them longer than a page. After a handed-over look the rows go in three ways: `delete`, `update`, `drop table`. After the next look the name is in no byte of the file as it was handed over. It fails without the line.
- **One more** in `tests/statements.rs`: a plugin that sets the pragma is refused.
- **The size of a save:** overwritten pages go over too. The agent notes how many parts a deletion of 1,000 rows hands over with the line and without it.
- **The trap:** the test has to look at the file put together from the handed-over parts, and not at SQLite's own memory.

### A book with a database can be played

**Changed:** `book.ts`, `stage.ts` where the test has to reach the database's bytes, a new `web/plugin-kit/src/book-database.ts`, and `src/testing.ts`, which exports the new type.

`playBookInTurn` takes one field more. `playBook` still refuses such a book, and its sentence names `playBookInTurn`.

```ts
database?: {
  /** The plugin's file whose rows the book tells. */
  file: string;
  /** Makes the bytes of what a book lays there. Without it: these tables with these rows. */
  made?: (laid: { schema: string[]; rows: Record<string, unknown[][]> }) => Uint8Array | Promise<Uint8Array>;
  /** For each table of the book a question that gives its rows. Without it: each table as it stands, with its rowid first. */
  asks?: Record<string, string>;
};
```

**How it compares:**

- The player keeps what each of the book's tables holds by then, by the rows' numbers: those laid at first, less `gone`, plus `new`.
- After each message it asks the file, if its bytes changed or the book has a `database` on this line. All tables are compared, and not only those that the line names.
- With `asks`, a question that gives as many columns as the book's rows has the number first, and it counts. One that gives a column less leaves the number out. Then **order counts within one visit alone:** the player sorts the book's rows by their first column after the number, and else keeps their order. The question does the same: `order by visit, n`.
- **Why:** an older visit that Rust writes again gets higher numbers, as in 38 of the 272 evenings, and the new tables have none. Step 6 has the cases where that shows.
- A table that the book has and `asks` does not is an error.
- Numbers compare by value, as in the drawing.
- In the book's `laid`, statements that begin with `create trigger` run after the rows are in.

**The clock.** A run's first line may have `ahead`: whole seconds that the computer's clock is ahead of LeafPeek's. Where a line has no `clock`, a state sets the clock to its `time` plus `ahead`. Without `ahead` nothing changes.

**Tests, in this order,** in `web/plugin-kit/test/testing.test.ts`, with a plugin of a few lines and small books written there:

1. a book in which a row comes, changes and goes is played without a difference;
2. each of these is told with its line: a row missing, one too many, two of one visit in another order, a value changed, a table that only the book has, and a row written one message late;
3. a laid database is there when the plugin starts, and its rows are no news;
4. `made` and `asks`: the plugin has other tables than the book, and both agree. So do the book's rows of the visits 1, 2, 1 with the plugin's of 1, 1, 2;
5. a laid trigger that refuses gives the plugin "refused";
6. `ahead`: the plugin writes `clock.seconds()` and the state's time, which are as far apart as the line says. The same book without `ahead` differs;
7. a change of more than 1 MB, which goes over in pieces, is compared after its own message, and a hand-over that was refused once when it has gone over;
8. the three books that are played today still pass (`npm run test -w @leafpeek/plugins`).

**Also:** `npm run build:kit`, with `web/plugin-kit/built/node.mjs` committed. `npm run build:app`, if `rust/dev/tests/repository/built.rs` asks for it. `docs/plugins.md`, "A database" and "Trying it without the game". The capability `plugins/write-one`. The release note, under the heading for plugin authors.

**Done when** the tests pass, on Windows too, and no other book answers otherwise. It may be merged by itself.

## Step 1b: the new books, and what plays them

**Read first:** `rust/dev/src/visits.rs`, `market_store.rs`, `testing.rs`; `rust/market/src/proof.rs`; all of `rust/dev/src/played/`; the lists, section 6; CONTRIBUTING.md, "Answer books".

### What is written

| Book in `rust/books/` | What it holds | Written by |
|---|---|---|
| `market-visits-now.jsonl.gz` (new) | the 664 runs and all functions, both clocks apart, today's answers | `leafpeek-dev write-market visits` (new) |
| `market-store-now.jsonl.gz` (new, small) | every line of `market-store` whose answer by `proof/store.rs` is another today, **before** `but_for_nothing_yet` and `otherwise.jsonl` take anything out: `{"line", "answer"}` or `{"line", "read_only", "answer"}`. The first line says how many | `leafpeek-dev write-market store` |
| `market-played.jsonl.gz` (anew) | the 272 evenings, and those added below, clocks apart | `leafpeek-dev write-played` |
| `market-refused.jsonl.gz` (new) | 36 evenings in which the refused shop is opened | `leafpeek-dev write-played` too |

**New in `rust/dev/src/`:** `market_now.rs` (the command), `played/clocks.rs`, `played/market/refused.rs`. **Changed:** `main.rs`; `testing.rs` (`BOOKS` gets the new ones, or `cargo dev test` fails); `played/mod.rs` (`Of::Refused`, `ahead`), `played/playing.rs` (`ahead`), `played/tests.rs`.

**The old comparisons stay.** `visits` and `market-store` go on holding Rust to the books of 0.3. For the first two new files `leafpeek-dev market-now <book>` works the whole file out again and compares. `played` compares the other two, as today.

### The two clocks

**LeafPeek's clock** has every `time`, `read_at`, `picture_time` and `new_picture_time` of a message, and the `since` of an event. **The computer's** has `clock`, and every date in a database.

For each run two whole numbers are worked out. A function's line counts as a run of its own.

- **Back:** the smallest of LeafPeek's times in the run, rounded down, less 100. It is taken from all of them, which is exact.
- **On:** 0, or 15,000 days where the computer's clock would else be before 2001. A `now` of 0 in `told` does not count for that. It is added to `clock` and, in every table of the laid database, to `started`, `seen`, `time`, `read`, `ended` and `opened`. This rounds a small time by less than a millionth of a second.

`ahead` is the sum of both.

**In `market-visits` the clock of each time is this** (held against the callers in `analyzer*` and every number in the book):

| Clock | Times with a name | Times in a list, by their place |
|---|---|---|
| the computer's | `now` of `see`, `still`, `told`, `told_late`, `look`, `follow` and of the function `dates`; `seen` and `started` of `set` | the 4th and 5th entry of each visit in `dates`; the 10th and 12th of every check (`read`, `ended`), wherever one stands; the 4th of every name in `own` of `taken_over`, and in `ended` and `sold` of `earlier` |
| LeafPeek's | `picture` of `see` and `still`; `since` of `place`; `now` of `look over`, `see under`, `follow under`, `miss`, `pause` | – |
| stays as it is | `read` of a visit in `pieces_sold`: a count | the 5th entry of a piece in `pieces_sold`: a time of reading, but only which is earlier or equal counts |

**The writer knows the form of every step and function,** by the same lists as `proof.rs`, and does not go by the size of a number. It refuses a field or a list of numbers in a place that it does not know, and a `shut` that is a number. The test names how many times it moved for each kind.

### The evenings

1. **`clocks.rs`** changes a finished `Run`, in one place, for all evenings. `situations.rs`, `earlier.rs` and `chance.rs` go on writing one clock.
2. **`refused.rs`:** the six evenings of `market-held` that open the refused shop (1, 1002 to 1005, 1010), as messages like those of `earlier.rs`, and 30 by chance. The laid database has the trigger `refuses` in its `schema`. Rust runs it after the rows, as the kit does (`made` in `rust/market/src/proof/evening.rs`).
3. **What the given-up books alone show.** The agent looks through the runs' names in `market`, `market-together` and `market-held`: a shop being stocked, a sale that must not count twice. What no kept book has becomes an evening in `situations.rs`. The list, with "kept in" or "needs two programs", goes into the item.

### The common player in TypeScript

**New:** `plugins/test/market-book.ts`, `plugins/test/market-book.test.ts`, `plugins/test/market-otherwise.json` (an empty list).

- **It reads** a gzipped book, and lays `market-store-now.jsonl.gz` over the lines of `market-store`.
- **Two tables are handed in:** what plays each kind of run (`listed`, `checks`, …), and what answers each function.
- **After a step** it compares the fields in `then`. `then.visits` has only the changed fields of each visit, so it keeps the rest, as `Playing::step` in `visits.rs` does.
- **A kind that no table has** must be in a list `later`, with its step: `deal_colours` and `widths` come in 10a. Otherwise the test fails.
- **It gives back** how many answers of each kind were compared, and the test fails below the number written beside the kind.
- **A wanted difference** names line, place, new value and reason. One that is not needed fails.

### Tests, in the order in which they are written

1. `clocks.rs`: a state, an event with `since`, a laid database and a `clock`, each by hand. Two times 0.25 s apart stay 0.25 s apart.
2. `playing.rs`: with `ahead`, a visit is dated by the computer's clock.
3. **Nothing but the clock changed.** Each old evening and its new one are played, and the times in answers and rows put back. Times may differ by less than 0.00001 s, all else by nothing. Any other difference is looked at by hand: if Rust mixes up its clocks, players have that fault. It is then mended, and named in the item.
4. The same for `market-visits`, its functions too.
5. In every run that has both clocks they are at least 30 years apart, and LeafPeek's times lie below 1 billion. For each kind the test names how many runs have both, one or none: of `visits` some 254 and 44, `checks` only the computer's, `hovers` only LeafPeek's, `listed` none. (Times inside checks come on top.)
6. All 36 refused evenings log a refusal, and the shop's other visits are written.
7. `the_books_are_what_would_be_written_now`, for the two that `write-played` writes. For the other two `market-now` does it, in the list `BOOKS`.
8. `market-book.test.ts`, with a small book written there: a right answer, a wrong one, a field that came too late, an unknown kind, too few answers, a difference that is not needed.

**Planted faults,** each to be noticed by the new books:

- in `clocks.rs`: `read_at` forgotten; dates of the database forgotten;
- in `market_now.rs`: `own` not moved; the visits of `dates` not moved;
- in the Rust plugin, where `analyzer.rs` calls `visits.see`: `self.now()` in place of the picture's time; `state.time` in place of `self.now()`. The new evenings have to notice both; whether the old ones do is written down.

### How large the books get

Reckoned from today's books, in MB, gzipped: `market-visits-now` 1.6, `market-played` 2.8, `market-refused` 0.3, `market-store-now` 0.1. Together that adds 4.8 to the repository's history, once, to 134 today. A test refuses more than 2.2, 3.4, 0.5 and 0.2.

- **Every version stays in Git for good.** So while building, books go to a scratch file (`--into <file>`, new for `write-played` and `write-market`).
- **They are committed once,** in the last commit before the merge. If the review changes them, that commit is made anew.
- **Later cases** are tests in `plugins/test/`. What needs a book anew is gathered, and done once before step 11.

### What it must not touch

`plugins/market_analyzer/` (step 3), what the Rust plugin does apart from a mended clock, and the five closed books. `rust/market/src/proof.rs` is step 3's.

### Done when

- `cargo dev test` plays old and new books, and `npm test` has the player's tests;
- the numbers of runs, messages and answers stand in the item, and the new files and commands in CONTRIBUTING.md, "Answer books".

**Windows:** the full run. All new books are written to a scratch file there too, and compared unpacked with the committed ones.

## Step 2: the new tables, and the comparison

**Read first:** the records' sections 1 to 5, `resources/market-records.sql`, `one-day.sql`, and everything in `resources/trial/`. From step 1: the kit's book player. From step 3: `spot-price.ts`.

### Files

| New | What |
|---|---|
| `plugins/market_analyzer/store/tables.ts` | the statements of `market-records.sql`, one text each, and `user_version` 2 |
| `plugins/market_analyzer/store/days.ts` | the statements of `one-day.sql`; `due(…)`, which days are due; `sumUp(database, day, now)`, one day in one `whole`; the same without its sums, for a visit dated into a day already summed up, or before one |
| `plugins/test/market-database.ts` | gives a test a real database of the kit, by a plugin of a few lines that hands over its `leafpeek.database` |
| `plugins/test/market-new-form.ts` | changes an old store's rows into the new form, after `trial/change.py`. `item.spot` is worked out by `spot-price.ts`, with the kit's item tables; without them it ends with an error. Also makes bytes of a book's laid rows, for `made` of step 1a |
| `plugins/test/market-old-rows.ts` | for each old table the question that gives its rows from the new ones, for `asks` of step 1a |
| `plugins/test/market-days.test.ts`, `market-new-form.test.ts` | the tests below |
| `rust/market/src/proof/year.rs` | makes the made-up year after `trial/made.rs`, and the second store after `trial/plus.py`, each from a fixed seed |
| `rust/market/src/proof/same.rs`, `old-names.sql` | asks an old and a new store the same, after `trial/compare.rs`. Not with the trial's views: the new rows go into tables of the old form, which have the old indexes. That took a day from 203 seconds to 13 |
| `plugins/test/market-days-model.ts`, `market-days-second.test.ts` | every sum a second time without SQL, and both compared on stores made by chance |
| `tools/market-year.mjs` | the whole comparison as one command, after `trial/one.py` |
| `tests/node/market-records.test.mjs` | the same with a small store |

**Changed:** `rust/dev/src/main.rs` (`market-year <folder> [--small]`, `market-same <old> <new> <names.txt> <now> <whole>`), CONTRIBUTING.md.

**All that the trial used is in `resources/trial/`,** now also `made.rs`, `plus.py`, `one.py` and `spots.tsv`. It is only read: our own code is what the table names, and opens no file there. A missing file is an error, and never passed over.

**Node does not find `days.ts` under `./days.js`,** as plugins name their files. So `tools/market-year.mjs` loads `market-new-form.ts`, with what it imports, by `runnerImport` of Vite, which is installed. Plain Node cannot import `spot-price.ts` either, since its class declares a field in the constructor.

### Tests, in the order in which they are written

1. **The tables** are made by the kit's own SQLite, each statement by itself. An empty store has version 2.
2. **Sums by hand:** every case of `trial/hand.py`, one test each. Among them the three rows of the table in the records' section 3, and the records' criteria 5 and 13.
3. **3,000 stores by chance,** as at the end of `hand.py`: no sum of sold rows is higher than the most that one visit showed. The seed is fixed.
4. **All or nothing, and in order,** as far as one day goes: a statement that fails takes the whole day back.
5. **Due days:** the setting's limit to the second; the third-newest date with visits; fewer than three dates; a clock a year ahead.
6. **The new form:** from which price an offer is for the spot: `Silver Ore` 100,000, `Amethyst Ore` 200,000, equipment null. Then an old store with one of everything, made by hand, goes there, and `market-old-rows.ts` gives back every row, in its order within each visit. Then the same for every database that `market-store`, `market-played` and `market-refused` lay. Steps 6 and 11 rest on that.
7. **The year is the same each time:** the same seed gives the same rows, told by a checksum over them.
8. **The comparison with a small store:** 90 days of 20 shops, asked at noon of two days.

Visits with a whole number above 2^53, or a price without an end, are named in test 6. The kit refuses such a number.

### The whole comparison

`node tools/market-year.mjs <folder>` makes both stores. Then, for each store and each of the six days:

1. **The old store is cut at that moment:** visits and looks written later go, by their numbers, with all that belongs to them. Rust asks this one as the old store.
2. **It is changed, and summed up with that moment as now,** 40 days whole. Rust asks that one as the new store. Summed up at the year's end, the visits that day 60 asks for would be gone.
3. **Visits, offers, rows and sales,** kept and summed up together, are as many in both.

- **Asked:** everything in `compare.rs`. All 1,050 items, three worlds, days 60, 120, 180, 240, 300 and 364, at the moments in `one.py` (14:11 UTC).
- **The result:** how many of each kind were compared and how many differ. Each difference falls under one of the exceptions of the records' section 1 and is counted there, or the command fails. Since 2027-01-02 also: the visit before, all earlier ones of the shop, whether a seller had an item, and how many visits and rows there are.
- **The trial's numbers to hold it against:** 23,407 prices in the year and 23,667 in the second store, none different. Ours has 23,514 in the second store, which has more kinds of rows than the trial's (`resources/2027-01-02-step-2-the-comparison.md`). If prices are made in another way (`powf`, below), the numbers are written down anew: "none different" is what counts.
- **Time:** some 3 minutes a day in the trial, and 64 seconds for all twelve now.

**Planted, each has to show a difference:** visits kept for 25 days; `seller_world` left out; `own_price` left out; shops without a seller left out. In test 3: a look at only the next 7 days. Faults in the questions are step 7's: here the same Rust code asks both stores, and both answers would change alike.

**Size** (the records' criterion 16): the year played day by day is at most 20 MB as the file lies, and five at most 65.

### Traps

- **Midnight.** Asked there, a whole day and a part of one are the same, and step 7's two planted look-backs would pass.
- **Ties.** Every question that takes "the newest" says what decides where two are alike.
- **Two SQLites.** Node's own may read and cut an old file here. The new statements run in the kit's alone, since only that refuses what a plugin may not ask.
- **Names of columns:** each `max()` or `coalesce()` needs `as`.
- **`powf` and the like** can give another last digit on Windows. If the year's checksum differs there, the prices are made from whole numbers alone.
- **Memory.** Rows go in as values, 250 in one statement. The kit has no `json_each`, so the statements of `trial/change-over.mjs` are not copied.

### What it must not touch

The Rust plugin outside `proof/`, the kit, the books. 4a adds names to `proof.rs` meanwhile, and step 2 gives way. `change-over` is step 8's: `market-new-form.ts` is a test's tool, and step 8 is held to it.

### Done when

The whole comparison ran for both stores, its table stands in the item, all planted faults were noticed, and the small one runs in `npm test`, which says so where cargo is missing.

**Windows:** the full run, the year's checksum, and the whole comparison once.

## Step 3: a shop's list

**Read first:** the files below in `rust/market/src/`, whole; what plays them in `proof.rs`; `web/plugin-kit/src/helpers/shop-slots.ts`; `plugins/test/progression-tracker-bag.test.ts` as the model of a test; the lists, sections 1, 2 and 4.

### Files

**New in `plugins/market_analyzer/`,** each after the Rust file of its name:

| Built in this order | What to know |
|---|---|
| `field.ts`, `small.ts`, `ordered.ts` | only what JavaScript lacks: keys made of several values, the order of texts by their bytes, a counted set |
| `stacks.ts`, `spot.ts`, `spot-price.ts`, `worlds.ts`, `shops.ts` | small. Slots come from the kit (`slotOf`), NPC prices from `items` |
| `rows.ts`, `counts.ts`, `names.ts` | |
| `slot-sales.ts`, `stocking.ts` | they and `rows.ts` need each other's types |
| `pictures.ts`, `pairing.ts` | |
| `dates.ts`, `sold.ts` | the computer's clock |
| `plugin.waiting.yaml`, `index.ts` | the manifest as the Rust version has it, with `database: true`. `index.ts` draws nothing yet. From then on the test `plugins-use-the-kit` looks at the folder |

**New elsewhere:** `plugins/test/market-listed.test.ts`, `market-listed-rules.test.ts`; `rust/dev/src/market_questions.rs`.

**Changed:** `rust/dev/src/main.rs` (`market-questions listed <seed> <how many> <file>`), and `rust/market/src/proof.rs`, which gets names for questions that no book asks.

### Tests, in the order in which they are written

1. **The Rust tests beside the code:** `field` 2, `names` 1, `spot_price` 3, in `market-listed-rules.test.ts`.
2. **The functions of the book,** each as soon as its file is there, and never fewer than: `change` 7, `confirmed` 6, `news` 76, `rows_moved_up` 77, `sold_between` 33, `most_sold` 21, `pair` 21, `dates` 154, `pieces_sold` 517.
3. **The 32 runs `listed`,** with at least 987 steps `take`. A trial of 114 lines gave all of them right.
4. **Questions by chance,** below.
5. **Planted faults,** below.

`tests/pages.rs` and `tests/spot_price.rs` play the whole plugin, so their successors come in 9 and 10a. The item names each with its step.

### Questions by chance

`market-questions` makes lines in the form of `market-visits`, asks Rust, and writes question and answer to a file outside the repository. `LEAFPEEK_MARKET_QUESTIONS=<file>` gives it to `market-listed.test.ts`. Without it that one test says that it was left out.

**10,000 answers, of them:**

- 6,000 steps of `Listed`: shops of 1 to 24 rows with many alike, pages turned either way, rows that do not read, rows that sell or are taken out between two pictures, own shops being stocked;
- 4,000 of the functions above, and of what no book asks by itself: `spot_price`, `counts`, `names`, `worlds`, `shops`, and `items`, `left` and `whole_stack` of a row. Among the names are some with letters beyond U+FFFF and some from U+E000 on. Prices lie at each limit, from both sides.

### The ten planted faults

1. `stocking`: `<=` to `<` where two counts are compared. The trial did not notice it.
2. `stocking`: a limit of 2 in place of 1. The same.
3. `stocking`: the condition on `twice` left out. The same.
4. `stocking`, open in `faults-market.md`, line 67: `&& page.last` left out.
5. `stocking`, line 209: `AT_ONCE` one higher.
6. `slot_sales`, line 93: `0` to `1`, a last page of which no row read.
7. `rows`, line 60: a stack that counts as 0. Only the questions by chance for `items` reach it.
8. Texts ordered as JavaScript orders them by itself.
9. `dates`: a gap of exactly `LONGEST_GAP` counts as too long.
10. `null` and `undefined` taken for the same in a row's number.

Nobody may be able to see faults 1 to 3. Then the reason is written down; that no question found one is not enough.

### Traps

- **Keys.** In Rust a row's kind is compared by value. In JavaScript two equal objects are two keys. Each kind becomes a text with a sign between its parts that no name can have.
- **Order.** Rust's `BTreeMap` goes by key, JavaScript's `Map` by what came first. So TypeScript sorts.
- **Order of texts:** Rust goes by bytes, JavaScript by units of 16 bits, which differ between letters from U+E000 on and those beyond U+FFFF.
- **"Not known"** is `null` everywhere, as in the book. No field is left out.
- **Changed by accident.** Rust hands on a copy of a row, TypeScript the same object. So lists that are kept are `readonly`.
- **`counts.written`:** Rust writes 1000.0 and JavaScript 1000. Here it writes as JavaScript does. Step 6 compares `counted` as JSON. `read` takes both.
- **The moment now** is `i64::MAX` in `dates.rs`. `Infinity` takes its place.
- **Whole numbers:** what `divided` does above 2^53 is left out. The kit's database takes no such price.

### What both steps touch, and who gives way

Step 3 starts at once from `main`, and is merged after step 1. **So step 3 gives way each time.**

| File | Step 1 | Step 3 |
|---|---|---|
| `rust/dev/src/main.rs` | adds `write-market` and options | adds `market-questions`, and puts it in again after step 1 |
| `plugins/test/market-book.ts` | writes it | has a small reader of its own inside `market-listed.test.ts` until step 1 is merged, and then takes the common one |
| `rust/books/` | writes the new ones | reads `market-visits` at first, and `market-visits-now` afterwards |
| `CONTRIBUTING.md`, "Answer books" | writes it | adds its command afterwards |
| `rust/market/src/proof.rs` | does not touch it | adds to it |
| `rust/market/src/proof/evening.rs` | `made` runs triggers after the rows | does not touch it |

With the new book the numbers in tests 2 and 3 are the same. Only then is step 3 reviewed.

### What it must not touch

The kit, `rust/market/src/` but for `proof.rs`, `plugins/built/`, and any list of LeafPeek's own plugins (`own.ts`, `own_plugins.rs`). No `plugin.yaml`: that would hand the plugin to players.

### Done when

The book and 10,000 questions are answered without a difference, the ten faults are dealt with, and the full runs pass.

**Windows:** the full run. The questions are made and played there too, with another seed.

## Step 4a: checks, and price groups

A check is what LeafPeek read of one piece of equipment when the player pointed at it. This step says to which row a check belongs after rows moved, which checks of earlier visits still count, and which pieces share a price.

**Read first:** `checks.rs`, `later.rs`, `groups.rs`, whole; what plays them in `proof.rs`; who calls them (`analyzer/checking.rs`, `visit.rs`, `visits.rs`), and `store/earlier.rs`, which makes what `later.rs` is given; `rust/reader/src/tables/equipment.rs` beside the kit's `equipment.ts`; `rust/books/faults-market.md`, the lines on these files.

### Files

**New in `plugins/market_analyzer/`,** in this order:

| File | What to know |
|---|---|
| `spot.ts`, grows | a row's place by the scroll bar, two places compared, and the order of pages: top, between, bottom. The place itself is the kit's `ShopSpot` |
| `groups.ts` | needs a check's type and the kit's equipment table, nothing else |
| `later.ts`, the part without `Checks` | `changed`, `ways`, `origins`, `takenOver` |
| `checks.ts` | `samePage`, `moves`, then the class `Checks` |
| `later.ts`, the rest | `seenThen`, `follow` |

`slotOf` and the equipment table are handed in: `new Checks(leafpeek)`, and the table as the last argument of a function. So a test can hand in a made-up table.

**New elsewhere:** `plugins/test/market-checks.test.ts`, `market-checks-rules.test.ts`, `market-checks-asked.ts`, `market-checks-cases.jsonl.gz` (packed, as the books are: 1 MB of answers are 36 KB); `rust/market/src/proof/checked.rs`; `rust/dev/src/market_questions/checks.rs`.

**Changed:** `rust/dev/src/market_questions.rs` (`market-questions checks <seed> <how many> <file>`), `rust/market/src/proof.rs` (steps and functions that no book asks, and a second object of a run: the part of the own shop's visit before this one), `plugins/test/market-listed.test.ts` (the kinds of 4a are played in the new test; its list `later` names the test that has them), `CONTRIBUTING.md`.

### Tests, in the order in which they are written

1. **The Rust tests beside the code,** in `market-checks-rules.test.ts`: `checks` 1, `groups` 4. `later` has none.
2. **The functions of the book,** each as soon as its file is there, and never fewer than: `misfit` 5, `group_of` 11, `average` 9, `named` 9, `short` 10, `full` 30, `changed` 7, `ways` 3, `origins` 13, `taken_over` 195, `same_page` 163, `moves` 72, `needing_a_hover` 1.
3. **The 70 runs `checks`,** with at least 223 steps `look`, 128 `follow`, 89 `add`, 15 `tried`, and 13 `seen_then`. Its 10 steps `earlier` answer nothing. After each other step all fields of the object are compared, also those that only the next step uses.
4. **Questions by chance,** below.
5. **Planted faults,** below.

The checks inside the 298 runs `visits` are step 5's: what changes them there is the visit.

### Questions by chance

**10,000 answers, of them:**

- 6,000 steps of runs `checks`. A made-up shop of up to 30 rows is looked at in one to four visits, one after the other: pages are turned, rows sell, are taken out and are put up, one picture misreads, the bar does not read, pieces are hovered, rightly and in vain. What a visit saw becomes an earlier visit of the next one, as `store/earlier.rs` makes it. In between the steps of the own shop's parts: `opened`, `hold`, `together`, `next part`, `part from`, `top now`, `before`. Some runs get pages, numbers and places that fit nothing.
- 4,000 of the functions: those of the book, and those that no book asks: whether two checks, two pieces or two earlier visits are the same; `variation`, `record`, `is_average` and `order`. `type_name` is the kit's `typeOfKind`, and its tests have it.

**Nothing is tidied first.** Rows and places may be lists of unequal length, times may be equal or endless, and a stat may have a name that no table has.

### The ten planted faults

1. `canBe`, line 53 in Rust: the count is not asked.
2. `samePage`, line 59: the row that is gone is never the first one.
3. `moves`, line 83: two other rows, and nothing moved.
4. `followMoves`, line 532: one that is the only one of its kind is not known to be itself.
5. `only`, line 347: a loose check counts although two rows are alike.
6. Whether a check is among those `gone` is asked by object, and not by what it says.
7. What is `sure` is the same list as what is known `now`, and no copy.
8. `takenOver`: a check that a visit had as sold goes to a row for sale.
9. `origins`: two visits that counted other numbers of pages are compared by numbers.
10. `groupOf`: of two lines with one stat the first counts. In Rust it is the last.

**Open in `faults-market.md`** are changes near `checks.rs` line 59 and its neighbours (30, 53, 81, 93, 95, 431), and `later.rs` 66, 141, 142, 316, 318, 475, 481. They are faults that were planted in December and that no question noticed. None of them is known to be a fault of LeafPeek. Each is planted in the TypeScript too, and gets a question or a reason: `resources/2027-01-02-step-4a-planted-faults.md`.

### Traps

- **Clocks.** `see`, `add` and `follow` get the computer's clock: `now`, `read`, `ended`. Nothing here knows LeafPeek's. The step that calls them has both at hand, side by side.
- **Two bundles.** `checks::kind` has the bundle as the row says it. `Row::kind` has 1 for a stack of throwing stars. Both are a `Kind` here.
- **Same by what it says.** Rust compares two checks by their fields, JavaScript by object. That decides which ones are `gone`, which visits say the same, and whether the answer of before still holds.
- **Copies.** `sure` is a copy of `now`, and so is what `together` keeps and `next part` begins with. Checks, rows and sights are never changed in place here: a new one takes its place. Then only the lists and maps are copied. The sets inside `maybe` are replaced too.
- **Lists of unequal length:** rows and places (`zip`).
- **Order.** Of two checks that are equally good the first counts, so the order of `held` and `over` is part of the answer. Slots go by number, pages from top to bottom.
- **The kit's table refuses** a gender that is neither "F" nor "M", and a stat that no piece has. A damaged record has either, and a wrongly read description the second. Rust answers with nothing.
- **Endless numbers.** A time in a damaged record can be one, and `JSON.stringify` makes `null` of it. So a key made of a time has it as `String(time)`.
- **Gloves** have both attacks among their primary stats since 31 December, so two answers are others than in 0.3. The book `market-visits-now` has today's.

### What it must not touch

The kit, `docs/plugins.md`, `plugins/market_analyzer/store/` (step 2), and what the Rust plugin does. In `rust/market/src/proof.rs` this step goes first.

### Done when

The book and 10,000 questions are answered without a difference, the ten faults and the open ones are dealt with, what the questions by chance never make is written down and was looked at by reading, and the checks pass.

**Windows:** the full run, and the questions with another seed.

## Step 4b: hovers, and the item under the mouse

When the player points at a piece of equipment, the game opens a box with its description, and the box covers the row that it belongs to. This step says which row that is, and what the player is told while that is not certain or something does not read. A wrong row gives one piece's stats to another, and so a wrong price without any error.

**Read first:** `hovers.rs`, `under_mouse.rs` and `pairing.rs`, whole; what plays them in `proof.rs`; who calls them (`analyzer/checking.rs`, with `sight`, `checked_already` and `tell_under`); `rust/market/tests/unread_parts.rs`; `REASONS` in `rust/telling/src/readings_file.rs`; `rust/books/faults-market.md`, the lines on these files; the kit's `EquipmentNumbers`, `Unread` and `equipment.ts`.

### Files

**New in `plugins/market_analyzer/`,** in this order:

| File | What to know |
|---|---|
| `hovers.ts`, first half | the numbers of a description: whether they fit a piece, need a check, can be a row's, or speak against a check. Then the reasons, each as its code |
| `hovers.ts`, second half | a `Sight` (one description over the list), what two pictures did not show, the class for one hover, and the class `Places` |
| `under-mouse.ts` | what of a description did not read, in words and as codes; the class `UnderMouse` |

`slotOf` is not needed. The tables of items and equipment are handed in, as in 4a: `new Places(leafpeek)`, `new UnderMouse(leafpeek)`.

**New elsewhere:** `plugins/test/market-hovers.test.ts`, `market-hovers-rules.test.ts`, `market-hovers-asked.ts`, `market-hovers-cases.jsonl.gz`; `rust/market/src/proof/hovered.rs`; `rust/dev/src/market_questions/hovers.rs`.

**Changed:** `rust/dev/src/market_questions.rs` (`market-questions hovers <seed> <how many> <file>`; a run that has no fields of its own, as in the book), `rust/market/src/proof.rs` (the names of questions that no book asks), `plugins/market_analyzer/rows.ts` (its readers of damaged values are shared), `plugins/test/market-listed.test.ts` (its list `later` names the test that has 4b), `CONTRIBUTING.md`.

### Tests, in the order in which they are written

1. **The Rust tests beside the code,** in `market-hovers-rules.test.ts`: `hovers` 3, `under_mouse` 1, and the 2 of `unread_parts.rs`.
2. **The reasons:** the codes here are those of `readings_file.rs`, read from that file, no more and no fewer.
3. **The functions of the book,** never fewer than: `stats_text` 4, `not_read` 18, `every_code` 11, `unread_box` 15, `name_covered` 8.
4. **The 154 runs `hovers`,** with at least 2,261 steps `look over` and 388 `forget hovers`. Each answer has the checks that were made, the reason, the row found, the page, what a report says, and the five questions that only the telling asks.
5. **The 110 runs `under`,** with at least 670 steps `see under`, 662 `follow under`, 876 `miss`, 263 `forget under`, 32 `see box`, 30 `speaks against` and 26 `pause`. Each answer has the words and all that is kept.
6. **Questions by chance,** below.
7. **Planted faults,** below.

`checked_already` and `tell_under` put both files together with the checks of a visit. They stand in `analyzer/checking.rs`, and come in 10a.

### Questions by chance

**10,000 answers, of them:**

- **3,600 steps `look over`.** A made-up shop as in 4a, where many rows look alike: same name and price, the same name at another price, names cut short with "..." (no such row can be a piece's: the equipment table has no such name). The mouse rests on a row, goes to its right end, to the next row, or between two. The box says where it is by the hand, by itself, or moved by the screen's edge, and covers rows. While it is open the list is scrolled, a row sells or goes, the bar stops to read, another window lies over some rows, or another shop is opened. The same box stays when the page was turned.
- **2,400 steps of `under`.** An item stays for some pictures, reads in part, closes, comes back within and after two seconds, and is followed by another one or a box of which nothing reads. Reasons, rows and slots come from a few, so that the same ones meet again.
- **4,000 of the functions:** those of the book, and those that no book asks: `numbers` (what a value of the reader becomes, whether it fits, needs a check and can be called so), `agree`, `two_sights`, `codes`, and `one_named` of 4a asked with names cut short and with numbers without a name.
- **Two steps that no book has,** `ask hovers` and `ask under`: what the other questions do not say, such as `row_at`, `waits` for another hover, `told_of`, `is_of`, `name` and `spoke_against`.

**Nothing is tidied first:** rows and places of unequal length, rows in view that are not there, times that are equal, go back or have no end, a gender that is none, and a page that changes without the bar.

### The ten planted faults

1. `Hover.row`: two rows that look alike are told apart by their price, and not by their place.
2. `Hover.row`: with the hand known, nobody asks whether another window may lie over the list.
3. `#follow`: a hover goes on although the rows under it changed between its two pictures. (`look` asks the same again, and there nothing can notice it.)
4. `look`: while the page is not known, a row counts that only one of the two pictures read.
5. `see`: a hover still waits for its row after the page was turned.
6. `look`: a description that was there before the page was turned belongs to a row.
7. `look`: a hover still waits although the page has fewer rows than it seemed to have.
8. `over`: a row that was known before the hover is waited for only from that hover's own last picture.
9. `andIn`: a row that only one of two pictures read counts as in plain view.
10. `off`: a slot on another page counts as the one under the mouse.

**Open in `faults-market.md`** are 15 changes in `hovers.rs` and 7 in `under_mouse.rs` that could be seen and that no question noticed, and some limits moved a little. Each is planted in the TypeScript too, and gets a question or a reason: `resources/2027-01-02-step-4b-planted-faults.md`.

### Traps

- **Clocks.** Every time is LeafPeek's, but for the dates inside a check that `speaksAgainst` is given. They are compared with each other alone.
- **A hover is one object in two places:** the one in the last picture, and in the list of those that wait. What changes in one has to change in the other. All else that Rust copies is put in the place of the one before here, and never changed: rows, sets, and what two pictures did not show.
- **Sets in order.** Rust goes through rows by number. The first unread row decides in `no_cover_above`, the first and last row in question in `row`, and lists of rows are part of what is told.
- **Two sights are the same** without `place`, and a hover that goes on keeps its first `place`.
- **A row that is not known** is for sale, and a piece of equipment, for `pair` (`unreadPlace`).
- **The kit's table refuses** a gender that is neither "F" nor "M".
- **Lists of unequal length:** rows, places, rows in view. A row without a place has no top, and nothing is above, below or over it.
- **Letters** are counted as Rust's `chars`, not as JavaScript's units.
- **An empty name** is a name for some questions and none for others, as in Rust.

### What it must not touch

The kit, `checks.ts` and `later.ts` (4a's author mends them), `plugins/market_analyzer/store/`, `rust/market/src/proof/year.rs` and `same.rs` (step 2), and what the Rust plugin does. No `plugin.yaml`.

### Done when

The book and 10,000 questions are answered without a difference, the ten faults and the open ones are dealt with, what the questions by chance never make is written down and was looked at by reading, and the checks pass.

**Windows:** the full run, and the questions with another seed.

## Step 5: visits, and looks at shops without a name

A visit is everything that LeafPeek saw of one shop from its opening to its closing. This step says when one begins and ends, which rows belong to it, what sold since the one before, and which visits are to be written now. A look is the same for a shop whose seller does not read.

**Read first:** `visit.rs`, `visits.rs`, `looks.rs`, whole; what plays them in `proof.rs`; who calls them (`analyzer.rs` from `open` to `moved`, `analyzer/checking.rs`); `store/writing.rs` and `store/earlier.rs`, for what two programs on one file needed; `tests/unnamed_shop.rs`; `rust/books/faults-market.md`, the lines on these files.

### Files

**New in `plugins/market_analyzer/`,** in this order:

| File | What to know |
|---|---|
| `visit.ts` | `own`, `Watched`, and the class `Visit`: one shop window, or one part of the own shop's. Its checks are step 4a's |
| `visits.ts` | the class `Visits`, which turns pictures into visits to write; then `soldSince` and `compare`, which find sales |
| `looks.ts` | `OneLook` and `Looks` |

- **Neither file calls the hovers.** Step 4b reads a visit's `checks` and `taken` from outside, in `analyzer/checking.rs`, and that is step 10a's.
- **Nothing is written here.** `see` gives a list of visits with whether each has ended, and a look or null. Step 6 writes them.
- **`known`,** in which worlds a seller was seen, is handed in as a function. It is asked in the middle of a picture, so it must not throw.

**New elsewhere:** `plugins/test/market-visits.test.ts`, `market-visits-rules.test.ts`, `market-visits-asked.ts`, `market-visits-cases.jsonl.gz`; `rust/market/src/proof/visited.rs`; `rust/dev/src/market_questions/visits.rs`.

**Changed:** `rust/dev/src/market_questions.rs` (`market-questions visits <seed> <how many> <file>`; the answers tell of every visit of a run, and not of two objects), `rust/market/src/proof.rs` (a run `looks`, and steps that no book asks), `plugins/test/market-checks-asked.ts` (its steps are played on a visit's checks too), `plugins/test/market-listed.test.ts` (its list `later`), `CONTRIBUTING.md`.

### What two programs on one file needed

Two LeafPeeks can no longer have one database: a browser's part and a data folder have one owner at a time. So another program's records are always older than this one's start.

| In Rust | Here | Why |
|---|---|---|
| `Visit::before`, and the two conditions on it in `places` | goes | It is what another program saw sold since an opening that this one had not seen yet (`Store::opened_before`). With one owner no record of such an opening can be there |
| `Visit::shut`, `Visits::shut` | goes | It is only asked by `Store::others_opening`, to tell another program's opening from an old one |
| `Visits::stocked`, `told` | stays | a shop stocked before a new start, and seen open after it, sells nothing at that moment |
| `told_late`, `Visit::missed` | stays | the store can open after the first shop was seen: after "over", and while an old one is being changed |
| `seen_sold`, `counted` | stays | the parts of one program's own visit |
| `Visit::first` | stayed until 6a | Only the rule for another LeafPeek's records reads it (`store/writing.rs:255`). After a new start the plugin's own older records count as another's there. Step 6 decides, and the field goes if that rule goes |

**In the book** `shut` stands in most runs, and three runs have a step `seen before` that says what the other program saw. The test takes `shut` out of the book and says how often. Those three runs are asked of Rust again without that step, and kept: so they are still played to their ends.

### Tests, in the order in which they are written

1. **The Rust tests beside the code:** `looks` 12, in `market-visits-rules.test.ts`. `visit` and `visits` have none.
2. **The function `compare`,** 34 answers, as soon as it is there.
3. **The 298 runs `visits`,** with at least 7,936 steps `see`, 6,771 `look`, 13,404 `follow`, 281 `add`, 252 `told`, 63 `seen_then`, 9 each of `still`, `place` and `told_late`, and 4 `tried`. After each, all fields of all visits are compared.
4. **Of `unnamed_shop.rs`** what needs no store: that looks change no visit, that no row of a shop without a name goes to the seller who comes next, and that nothing of the own shop gets in. Its other cases play the whole plugin: 6, 7, 9 and 10a have them.
5. **Questions by chance,** below.
6. **Planted faults,** below.

### Questions by chance

**10,000 answers, of them:**

- 6,500 steps of runs `visits`, whole sequences of pictures. A made-up street of three shops, one of them the player's own, is looked at for some minutes. A shop opens, is scrolled and closes; another one comes at once, or the same one again after a moment, a minute or five. Sellers, titles, rows and the bar fail to read; a picture is sent again, comes late, or does not come. The own shop is stocked, opened and sold from, its button is covered, and its rows are taken out and put up. World, channel and the character's name are learned and lost. After a picture the open visit's checks get it too, as the whole plugin does it.
- 1,500 steps of runs `looks`, with the same pictures, in which fewer sellers read.
- 2,000 questions to functions: `compare`, `own`, `stock_of`.
- **Sales:** a step `sold since` asks a visit of a run against the record of another one of that run, whole or with parts left out.

**The clocks** are some 57 years apart in every run, and the distance changes in the middle of some: the computer's clock is set forward and back. Nothing is tidied first: times can be equal or go back, and pictures can have more than six rows.

### The ten planted faults

1. **Clocks:** `place` compares `started`, and not `began`, with the moment since when the channel holds.
2. **Clocks:** a new part's `first` is the time at which the visit `began`, and not when it `started`.
3. Exactly `GONE` seconds without the shop end no visit.
4. One picture without the shop ends a visit, however late the next one comes.
5. A shop seen again goes on with its visit, however long ago that began.
6. It goes on with a visit in another world.
7. A change that only one of two pictures read cuts the own shop's visit.
8. After a change otherwise, the next part keeps what the old view held at a place that did not read.
9. Of several stacks that can be the row, the first counts, and not the one with the least left.
10. A row counts for a look from a picture without "BUY ITEM".

**Open in `faults-market.md`:** `visit.rs` 56, 59, 77, 255, 290, 372, 407, 428; `visits.rs` 149, 224, 258, 571, 618. Each is planted in the TypeScript too, and gets a question or a reason.

### Traps

- **Two clocks in one object.** `started`, `seen`, `written`, `unread` and every time in `held`, `earlier` and the checks are the computer's. `began` is LeafPeek's, and so are `shown` and `missing` in `Visits`, and `taken` in `Looks`. So a moment is handed in as one object with a name for each, and never as two numbers in a row.
- **One visit, several places.** Rust has `Rc<RefCell<Visit>>`: the open visit, the ended ones, those without a channel and those that wait to be written are the same object, and go on changing. Here it is an object too, and nobody copies it.
- **What is not shared:** the top view, rows and counted rows that go from one part to the next. A `Counted` of the one must not be the other's.
- **`hold` takes `held` and `earlier` away** before it looks whether there is a view.
- **Order** in `rows`, `order`, `stacks` and `ended`: the store writes rows in it, and of equal ones the first counts.
- **The first of equal ones:** `min_by_key` gives the first, and a sort keeps the order.
- **Equal pictures** are equal in everything, also an item's number and category. `showsAs` is another question.
- **Halves** go to the even number where the place of a page is worked out (`round_ties_even`).
- **An empty text** says as little as none for a seller, a title and a map, but a world that is an empty text is one.

### What it must not touch

`checks.ts`, `later.ts`, `hovers.ts`, `under-mouse.ts`, `store/`, the kit, `proof/year.rs`, `proof/same.rs`, `proof/old-names.sql`, and what the Rust plugin does. `proof.rs`, `market_questions.rs` and the list `later` are 4b's too: whoever is merged second puts both together.

### Done when

The book and 10,000 questions are answered without a difference, the ten faults and the open ones are dealt with, what the questions by chance never make is written down and was looked at by reading, and the checks pass.

**Windows:** the full run, and the questions with another seed.

## Step 6a: the store writes

Every shop visit becomes rows in the plugin's database, and every look at a shop without a name. This step says what is written, when it counts as kept, and what becomes of it when the database refuses. A mistake here loses a player's records, stores a sale twice, or makes a wrong price months later.

**The line between 6a and 6b:** 6a has everything that changes the file, and what it has to ask for that: the shop's visit before, the worlds of a seller, the old price of throwing stars. 6b has every question that a shop, the page or the panel asks.

**Read first:** `store/writing.rs`, `store/earlier.rs` up to `record`, `store/unnamed.rs` (`write_look`), `store/opening.rs`, `analyzer.rs` from `write_all` to `close`; `visits.ts` (`soldSince`, `compare`, `toldLate`); `store/tables.ts`, `store/days.ts`; section 5 of the move; `docs/plugins.md` on the database, and `web/plugin-kit/src/database.ts` with `database-saving.ts`.

### First question: which rules for two programs stay

One database has one owner at a time. So every record in it is this run's own, or is older than this run. Rust keeps in `mine` which visits this run wrote, and takes all others for another LeafPeek's, also the plugin's own from before a new start.

| In Rust | Here | Why |
|---|---|---|
| `others_opening`, `opened_before` | go | They look for an opening that another program recorded while this one had not seen it yet. `Visit::shut` and `before`, on which they rest, went in step 5 |
| The same check in `stocks` | goes | "Another LeafPeek has seen it open since" cannot be |
| `mine`, `not_mine` | go | Nothing asks any more who wrote a record |
| `without_others` | goes | It leaves out sales that a visit at the same time has counted. Two visits of one owner to one shop are never at the same time |
| `before_it` | goes | It passes over records from the time of this visit. With all records one's own it gives back what it was given: the loop ends at the first record, or finds none that fits. **After a new start with the clock set back it takes the plugin's own older visit for another program's, compares with the one before that, and leaves real sales out.** That is a fault of Rust's, and not carried over |
| `as_of`, and `Visit::first` with it | go | They take back what another program can have seen later than this visit began |
| `mostSold` in `slot-sales.ts` | goes | Only `as_of` asks it. Its questions in the kept cases go too, and by chance they are no longer asked of TypeScript |
| `also` in `shared_later`: a second opening of the same shop within 5 seconds | goes | One owner writes one record of an opening. An old store can have two, see below |
| The second half of `last_before`: another visit beside a last one without rows | goes | Such a last one was only just begun by another program |
| `shared` for the first part since an opening | becomes one line | What it knows is what it sold |
| `since`, the table `counted` | stay | Each part of an evening keeps all that sold since the opening |
| `evening`, `stored`, and the larger number of both (`known`) | stay | Of one owner they change no answer (below). **An old store can have an evening that two programs recorded,** and a part written after the change must not store their sales again. It costs one question for each write |
| `compared_with`: a record that knows no place is passed over, but never into another opening | stays | After a glimpse or an end, by one program as by two |
| `of_another_opening` | stays | The rule above asks it |
| `stocked`, `open_now`, `opened`, `missed` | stay | A shop stocked before a new start, and seen open after it |
| `finished = 1` for all at opening | stays | A visit that an end left open is over |

**How it is proven.** Rust is asked the same evenings twice: once as it is, and once as if every record were its own (`Store::pretend`). Where no clock was set back before a new start, both answers have to be the same. Where one was, only the second is the plugin's.

**The case, tried in Rust:** a shop has 2 Opal, then 20 after it was stocked anew, seen for 20 seconds. The clock goes back by 15 seconds, LeafPeek starts again, and the shop has 15. Rust finds no sale, since it compares with the 2. Here 5 are sold. By chance it does not come up: in 120,000 steps in which Rust forgot its records after such a start too, no answer differed.

**Three differences on purpose** follow from it, each with its own test:

1. A sale after a new start with the clock set back is counted. Rust leaves it out.
2. In an old store with two openings of one evening, a part is held against its own opening alone. At worst a sale is left out; none is stored twice.
3. A visit that is written again is only held against visits with a lower number. Rust takes the shop's last one, whatever its number. In Rust no such case comes up. Here it does: after "over" several visits are written again, one after the other.

### Second question: does anything but summing up leave a gap in the visits' numbers, or close one

| Looked at | Found |
|---|---|
| A write that is taken back | No gap. SQLite takes the number back with the rows, and the next visit gets it. Tried in the kit's own SQLite, by `whole` and by a trigger that refuses |
| Visits that Rust deleted | There are none. Nothing in `rust/market/src` deletes from `visits`, and nothing in version 0.3 or in the history did. It deletes only rows that belong to a visit, and notes in `stocked` |
| Old stores | In the 146 stores that `market-store`, `market-played` and `market-refused` lay there is no gap, and none comes up in 2,035 changes to their visits. Neither made-up store of step 2 has one in its 36,683 visits |
| The change of an old store | Numbers are kept, so no gap comes up as long as every visit comes. Step 8 has to see to the rest |
| A number that comes twice | **Yes, this closed one.** SQLite gives the highest number plus one. Once the highest visit was summed up, the next shop got its number, and the gap was gone. `item.first`, `world.last` and `own_price.visit` would also have named another visit |
| After "over" | The file that is opened again is an older state of itself. Its numbers go on from there, and no gap comes up. But a visit in memory can have a number that the file gives to another one: so each write looks whether the number is still its own |

**The last but one is prevented in the tables:** `visit` and `unnamed` are `autoincrement`. SQLite then keeps the highest number that it ever gave. Tried in the kit: it is allowed, it goes back with a `whole` that is taken back, and explicit numbers move it on. It costs one page of 4 KB. Step 2's comparison has to say the same as before.

**So the condition holds,** and both rules by a missing number could be used. The one on a shop's visit before belongs to 6a. The one on sold pieces was dropped on 2 January 2027 (step 6b). Whether a number is missing above a visit is one question: are there fewer visits above it than numbers that were given.

**For step 8,** beside what stands there: after the change `sqlite_sequence` must have the old store's highest number, also where that visit was summed up at once.

### What the book does not have

The outline and the lists say that `market-store` holds the plugin to what it writes, by `wrote` and `rows`. **It does not.** Both are steps that prepare a question: `rows` puts rows into the store, and `wrote` tells Rust to act as if this run had written some. Nothing in the book says from which visit rows come. So `wrote` and `rows` belong to 6b, where the book's questions are played.

What holds 6a to Rust instead:

- **Questions by chance,** below: Rust writes what the same pictures give, and tells all its tables.
- **The evenings** `market-played` and `market-refused` say after each message which rows changed: 1,526 and more changes. They need the whole plugin and come in 10a.

### Files

**New in `plugins/market_analyzer/`,** in this order:

| File | What to know |
|---|---|
| `store/before.ts` | the worlds that a shop's visits can have, its last finished visit, the one that a visit is compared with, and what that one saw (`VisitRecord`). It only asks |
| `store/writing.ts` | a visit with all its rows, a look, a note that a shop is being stocked, a channel learned later. Each is one `whole` |
| `store/opening.ts` | opens the file, makes the tables, sets a damaged one aside, ends visits that were left open, and gives the notes on stocked shops |
| `store/problem.ts` | the word by which the kit says what went wrong |
| `store.ts` | the class `Records`: what waits, what is written and not yet saved, and what is done after each refusal |

**New elsewhere:** `plugins/test/market-store.test.ts` (rules, refusals), `market-store-damaged.test.ts` (a damaged value in every column), `market-store-ends.test.ts` (an end at every point), `market-written.test.ts` with `market-written-asked.ts` and `market-written-cases.jsonl.gz` (against Rust), `market-reader.ts` (the stand-in for what the kit hands over to); `rust/market/src/proof/written.rs`; `rust/dev/src/market_questions/written.rs`; `resources/2027-01-02-step-6a-planted-faults.md`.

**Changed:** `store/tables.ts` (`autoincrement`), `visit.ts` and `visits.ts` (`first` goes), `slot-sales.ts` (`mostSold` goes), their tests; `rust/dev/src/market_questions.rs` (`market-questions written <seed> <how many> <file>`), `rust/market/src/proof.rs`, `store/reading.rs` (the old price of stars for a test); `CONTRIBUTING.md`.

### What is written, and how

- **A visit is one `whole`,** with everything that it asks beforehand. First its old rows go, then the new ones come: a store that is nearly full then has the room that it had.
- **Each write looks whether the number is its own:** the same seller, and the same start. Else the visit is added anew.
- **The old price of throwing stars** is worked out here once and stands in `offer.was`: the lowest that the seller's last finished visit before asked for the item, unless this visit still has one of its prices.
- **`own_price`** gets nothing. It is written only when a day is summed up (`tables.ts`), and until then the visits say it. The same goes for `item.first`, `item.seen`, `world.last` and `total`.
- **`counted`** is written for the own shop from its opening on; **`stocked`** while it is being stocked, and it goes with the first part that is written since.
- **A shop's visit before** is none where a number above its own is missing (decided in step 2).

### When something counts as kept

`Records` has two lists. **What waits** is still to be written. **What is not saved** was written, and the kit's `saved()` has not said yes since. Both go with the page if it is closed, and the panel counts both.

| The kit says | What `Records` does |
|---|---|
| "full", "too long", "too much" at a change | that one and all after it wait, in order. Tried again after 10 seconds |
| "too long" or "too much" for one thing alone | each one's tries are counted. After three, what is behind it is tried in the same moment. If a visit or a look of those can be written, those before it are dropped and counted as lost. Else all waits on |
| "full" at the hand-over | nothing is given up. The next change says "full" too, and waits. `saved()` is asked again every 10 seconds |
| "not saved" | the same, and changes go on |
| "over" | what is not saved goes back before what waits, in the order in which it was written. The file is opened again after the drawing, at once, but not twice within 10 seconds. The notes on stocked shops are told anew (`toldLate`), then all is written |
| "refused", or any error of the visit's own | it is dropped and counted, the others are written |
| at opening: "damaged", or a row whose own number is damaged | the file gets another name, and a new one begins |
| at opening: all else, or a file of a newer form | it stays as it is, everything waits, and it is tried again every 10 seconds |

### Tests, in the order in which they are written

1. **The tables:** the number of a visit that was summed up does not come again; the 23 tables are the same but for that.
2. **The visit before,** by rows laid by hand: another world, a world that is not known, a glimpse passed over, an opening not passed over, an old record without places, a missing number above it.
3. **Against Rust,** below, kind by kind: one visit; one written again; the own shop from its stocking to its end; a new start.
4. **The Rust tests' successors.** Of `refused.rs`: a first write that failed and the next shop's number; a second write that failed and the rows from before. The older database is step 8's, the clock is a function of step 3, and the two on waiting for a lock have no successor: nobody holds the file. Of `crashes.rs`: all nine, where "locked" becomes "full". Of `unnamed_store.rs`: a look written and written again, whole or not at all, and on a full store.
5. **The five steps** with the own shop (below).
6. **Criterion 17:** each row of the move's second table and a new start while a shop is open, with the records afterwards, and once more after another start.
7. **An end at every point,** below.
8. **Questions by chance, and planted faults.**

**The own shop, in five steps.** It is being stocked with 9 of an item, and the store notes that. It opens: part 1 is written, and the note goes with it. Neither is saved yet. Two are sold, part 1 ends, and part 2 begins. The kit says "over": the database that is opened again has no part 1, and has the note. Part 2 has to be compared with part 1, and the two that sold are counted once. If `toldLate` gets an empty list, they never are.

**An end at every point.** An evening with several shops, the own one among them, and a look is played once without an end. Then once for each statement and each save in it:

- **The kit says "over" there,** before the statement and after it, and before a save and after it. The evening goes on. At its end every table is that of the evening without an end.
- **The program ends there.** What the file then has is one of the states after a whole visit, never one between. After the next start and the rest of the evening no sale is stored twice, and no row is without its visit or item.
- **"full" there,** for a statement. The evening goes on, and ends with the same tables.

### Questions by chance

**10,000 steps** of `market-questions written`, on step 5's street of three shops: each picture goes through `Visits` and `Looks`, what they give is written, and then all tables are compared, row by row and in their order (`OLD_ROWS`). In between a channel is learned, and the program is ended, with a goodbye or without one, and begins again on the same file.

- **Rust's records count as its own,** also after a new start (`Store::pretend`). In half of the new starts without a clock set back before, Rust forgets them as it does in play: the answers must not change by it.
- **The old price of throwing stars** is asked of Rust right after the write, since Rust works it out at each question.
- **Not asked:** a store that refuses, a summed up day, and an old store. Rust has no such thing, or has it otherwise. They are tested by hand.

### The ten planted faults

1. A visit counts as kept once it is written, and not once it is saved.
2. `toldLate` gets what waits, and not what is not saved.
3. After "over" the order is that of the last write, and not of the first.
4. A visit's number is taken as its own without looking at its start.
5. The number stays at the visit after a write that failed.
6. The old rows go after the new ones have come.
7. A visit that is written again is held against the shop's last one, whatever its number.
8. A glimpse is passed over into the evening before.
9. A missing number above the visit before is not looked for.
10. The price of stars is that of the visit that it is compared with, and not of the last finished one.

### Traps

- **`whole` takes no second one within it,** and no promise.
- **`saved()` settles later.** By then the database can be another one, or the visit can have been written again. So each answer is held against the database that it was asked of, and against the number of writes at that time.
- **After "full", "too long" and "too much" the whole is taken back** also where the error was caught within it. So nothing within a `whole` catches an error.
- **`visit.number` is set within the `whole`** and goes back when that fails.
- **A name of a world or seller, and its pair,** is there before the visit that names it. A test's trigger that refuses a seller's visits asks for the seller's name.
- **Texts that are compared as texts** have Python's form, with a blank after each comma: `place.shown` and `stats.text`. `counted.sold` is read, and has JavaScript's.
- **The order of rows** within a visit is part of the answer, and `n` keeps it.
- **A damaged record** can have a number beyond 2 to the power of 53, a text that is no UTF-8, or bytes. The kit then refuses the whole answer, and one record would stop every later visit to that shop. So stored records are read in one place, `readable` in `store/before.ts`: what cannot be read is left out there, and who asks says what that means.
- **Times** go into the file by the computer's clock. `Records` is told the time and never asks for it.

### What it must not touch

The kit, `days.ts`, `tools/market-year.mjs` but for what its checksums show, the books of 0.3, and what the Rust plugin does.

### Done when

The two answers are proven, 10,000 steps are answered without a difference that is not named, an end at every point ends as said above, the ten faults are noticed, and the checks pass. The size of a file in which each visit was written many times is measured and written down here.

### What came of it

- **Steps by chance:** 80,000 steps from eight seeds have the same rows as Rust, and no answer differs. After the reviews 100,000 steps from ten seeds were asked again, and only the fifth difference below came up. Five of their sequences are kept with Rust's answers (526 lines).
- **An end at every point:** an evening of 450 calls of the database and every hand-over in it. What is refused at the goodbye has no later try: the shop that is still open then can lack its last 10 seconds, and the player's log says so.
- **The file does not grow by writing a visit many times.** 60 days with 100 visits each, and all older than 40 days summed up:

| Each visit written | The file | Free in it |
|---|---|---|
| once | 11.6 MB | 0.08 MB |
| 10 times | 11.9 MB | 0.09 MB |
| 60 times | 11.9 MB | 0.09 MB |

- **One write takes 0.4 milliseconds** on the Mac, and 95 of 100 take less than 0.6. That is without the hand-over to LeafPeek.
- **No damaged value in a stored record stops a later visit.** Every column of every table that is read was given 13 such values, one at a time. In Rust some are an error each time, and no later visit to that shop can be written. That is a fourth difference on purpose.
- **A file with a row whose own number is damaged is set aside whole** (decided 2027-01-02), as any damaged file is. SQLite gives the next row the highest number plus one, and the kit gives none beyond 2 to the power of 53. The kit has no way to copy a database, so taking out the row alone would have changed a player's only file.
- **Rows under a number that no visit has yet** go when a visit or look gets that number. One damaged `place.visit` would else have kept every later visit from being written.
- **Known, and not built:**
  - A damaged `visit.finished` or `visit.world` makes its visit invisible. So its sales are found and stored a second time, once for each such visit.
  - The same comes from a damaged name of a world, for the seller's visits whose world does not read.
  - At the goodbye, what stands behind a visit that had fewer than four tries is lost with it.
- **Known limit:** "too long" means 5 seconds for a statement. Two visits that both take too long, tried in one go, can take 10 seconds, after which a plugin is turned off. Nothing like it was ever seen.
- **A damaged row of `counted` is not a missing one** (decided 2027-01-02):
  - It still marks an opening. Nothing passes over it into the evening before.
  - What the evening has stored already is not stored again.
  - At worst the next part lacks a sale. None is made up.
- **A fifth difference on purpose:** a visit can be written as of one shop, and turn out to be of another once its world reads. What its record had of the first shop's opening then goes with its other rows. Rust keeps it, and makes up sales by it: 51 for 1 in a played case. It came up once in 100,000 steps by chance.
- **What waits in memory:** a visit with 12 rows takes 24 KB, one with 18 rows 35 KB. Eight hours without room, with a new shop every 15 seconds, are 1,920 visits and 46 to 67 MB. `Records` sets no limit of its own. The limit is the browser's for a plugin's memory. Chrome 159 on the Mac names 3.76 GB for a page, and says nothing for a plugin's part.
- **What was wrong here:** `wrote` and `rows` prove nothing of writing (above), and what loses sales after a clock set back is `before_it`, not `without_others`.

**Windows:** the plugins' tests, and the questions with another seed.

## Step 6b: the store is asked

Every question that a shop, the page or the panel has for the records is asked of the new tables. This step says which questions there are, what each does with a record that cannot be read, and how each answer is held against Rust's. A mistake here shows a wrong price, hides a sale, or takes an old sale for a new one.

**The line between 6b and 7:** 6b gives rows: listings, sold pieces, sales, names, worlds, earlier visits. 7 makes prices and words of them: `values`, `low`, `own_last`, `item`, `checked`. Nothing in 6b changes the file, but for two mends in `store.ts`.

**Decided on 2027-01-02** by the Mac session, which leads this move:

- TypeScript answers the kinds 11 to 14 of step 2's comparison here, and `older` goes.
- `earlier` gives lower numbers alone, and none older than a summed up one.
- A question of the book can come later, as long as no step that changes the store can be put off. A test holds that.
- `Records` asks the store, and counts the changes. Whoever asks can tell "nothing there" from "could not be asked", so that no empty answer is ever written down or told as a fact.
- A sold piece that is still dated after now counts in no price, and gets no other date. That is all: no rule looks for a missing number or a next visit. This takes the place of an earlier decision of the same day.
- A visit that was refused and dropped may come back, as long as no later visit of its own shop has a record.
- A record that cannot be read is never taken for a smaller one: where it could bring back an older price, or put a check on a wrong piece, what is older ends there.

A review of this step by a fresh reader came before the last three.

**Read first:** `store/reading.rs` and the questions of `store.rs`, `store/earlier.rs` from `earlier` on, `store/unnamed.rs`, `sold.rs`; `store/before.ts`, `store/days.ts`, `store.ts`, `names.ts`, `worlds.ts`, `sold.ts`, `later.ts`; `proof/store.rs`; `market-book.ts`, `market-new-form.ts`.

### First question: which questions there are

| In Rust | Who asks | Here |
|---|---|---|
| `worlds_of`, `previous` | shop, page; each write | there since 6a (`knownWorlds`, `comparedWith` with `recordOf`) |
| `worlds`, `newest_world` | page, a shop without a world | `store/names.ts` |
| `items`, `identity` | page, to sell | `store/names.ts` |
| `counts`, `listing_count`, `last_seen` | panel, page | `store/names.ts`. `counts` adds `total`; `listing_count` does not, since "Newest listings" ends at the oldest whole visit |
| `listings_of`, `newest_listings`, `in_places` | prices, page, to sell | `store/listings.ts` |
| `unnamed_of` | prices | `store/listings.ts` |
| `checked_listings` with `alike` | prices, page | `store/listings.ts` |
| `own_listings`, `own_had` | own last price, page | `store/listings.ts`; both also ask `own_price` |
| `sales` with `stacks_sold` | prices | `store/sold-pieces.ts` |
| `sold` with `shops_that_sold`, `sold_in`, `sold_slots`, `visits_of` | prices | `store/sold-pieces.ts` |
| `earlier`, `saw`, `had` | a second hover | `store/earlier.ts` |
| `changes`, `changes_of_others`, `changes_but_looks`, `written_of` | panel, page, checks | counters in `Records` |
| `stocked`, `kept`, `unread` | panel | there since 6a in another form (`stockedShops`, `unsaved`, `trouble`) |
| `listings_since` | nobody but the book | in the test alone |

`item.first`, `item.seen`, `world.last`, `own_price` and `total` are written only when a day is summed up. So each question that needs one of them takes that **and** the whole visits.

### Second question: what goes away, and why

One database has one owner, and it is open or it is not.

| In Rust | Why it goes |
|---|---|
| `others_writes`, and each answer that is kept with its version | No other program writes. Names and worlds are asked anew each time. Whether anything is kept at all, the time at the end of step 7 says |
| `awaited`, `ready`, `take_late`, `hurry`, `unhurry`, `ask_again` | Nobody holds a lock to wait for |
| `until` | No store stays in memory alone: what waits is in `Records` |
| `Lacks`, `no_looks`, a store for reading alone | There is one form of the tables. Old files are step 8's |
| `mine`, `before_it`, the second half of `last_before` | as in 6a |
| `stack_was` as a question | `offer.was` has the old price of throwing stars, worked out once as the visit is written. Laid stores come over with that price (`STARS` in `market-new-form.test.ts` counts them). `stacks_sold` stays: older stores have sales by the star |

### Files

**New in `plugins/market_analyzer/store/`:** `names.ts`, `listings.ts`, `sold-pieces.ts`, `earlier.ts`, as the table says. Four small files in place of one `reading.ts`, which is 655 lines in Rust.

**New elsewhere:** `plugins/test/market-store-asked.ts` (the book's questions and its forms of answers), `market-store-book.test.ts` (the book), `market-reading.test.ts` (rules, and damaged values), `market-asked.test.ts` with `market-asked-cases.jsonl.gz` (by chance); `rust/dev/src/market_questions/asked.rs`; `resources/…-step-6b-planted-faults.md`.

**Changed:** `store.ts` (two mends, `ask`, the counters), `store/before.ts` and `store/writing.ts` (small functions for the mends, and no other SQL), `market-book.ts` and its test, `market-store.test.ts`; `proof/written.rs`, `proof/same.rs`, `tools/market-year.mjs`, `market-records.test.mjs`; `CONTRIBUTING.md`.

### The kept book

`market-store` has 7,505 steps in 113 runs. Counted on 2 January 2027:

| Steps | Many | Whose |
|---|---|---|
| The store's questions: `worlds_of` 471, `counts` 250, `previous` 216, `newest_world` 201, `earlier` 109, `sold` 54, `checked_listings` 51, `_had` 18, `listings` 14, `sales` 12, `identity` 9, `items` 3, `listing_count` 1, `last_seen` 1 | 1,410 | 6b |
| `rows` 461, `wrote` 452 | 913 | 6b, they prepare |
| `own_last` 4,030, `values` 114, `checked` 36, `low` 10, `item` 9 | 4,199 | 7 |
| The page: 683 parts and cards, 217 of searching and turning, 83 new pages | 983 | 9 |

- **Most runs mix questions of three steps,** and the player ends a run at a step that nothing answers yet. So a question of a run without `of`, and a step of the page, may be named in `later` with its step: none of them changes the store. All other steps still may not.
- **`rows`** names old rows by their numbers, which the new tables do not have. So the old store is changed, and comes over anew before the next question.
- **`wrote` does nothing here.** It tells Rust which records are its own, and nothing asks that any more.
- **Tried:** the seven kinds that 6a's functions or one statement can answer were played on 2 January. `worlds_of`, `newest_world`, `identity`, `listing_count` and `last_seen` gave no other answer, `counts` one, `previous` eight.

**Lines that are to differ,** each named in the test with its reason:

| Lines | Why |
|---|---|
| `previous` 6454, 6716, 11789, 11791, 11917, 12003, 12028 | Rust's answer has a higher number than the visit that is asked for (6a, third difference) |
| `previous` 12037 | `before_it`: Rust takes the last visit for another program's (6a, first question) |
| `earlier` 12040 | Rust also gives visit 3 to visit 2. Two more lines have such a visit, 11833 and 11884, and answer nothing anyway |
| `counts` 11875 | Rows with a number that the kit refuses |

**Numbers that the kit refuses** stand in the store at 8 of the 1,410 questions: lines 11822, 11826, 11833, 11835, 11857, 11874, 11875 and 11881. There they are only in `listings`. `withoutOdd` leaves out their whole visits, which makes missing numbers: shops would count as new, and sold pieces as too old. So here **only the rows go, and the visits stay.** What then differs is named. No other store of the book lacks a number.

**What the book does not ask at all:** `worlds`, `own_listings`, `own_had`, `in_places`, `unnamed_of`, and the counters. It has no look without a name. `identity` and `_had` come from one run each. All of these are held by questions by chance and by hand.

### What differs from Rust on purpose

- **Sold pieces dated in the future.** Rust takes every sold piece dated from the look-back on, also one in the future (`found.retain`).
  - **The rule:** a piece that is still dated after now once `right` is done counts in no price, and is given no other date. This is about prices alone: the piece stays in the records, and wherever a player sees what was sold it is not hidden.
  - **Why no better date is looked for.** First it was to get the date of the next visit, where a missing number says that the visit before can be gone. Two cases speak against that:
    - **A shop's first visit:** there "a number is missing between the store's beginning and the piece's" is true as soon as anything was summed up, and so says nothing.
    - **A break right after the evening with the wrong clock:** a glove is seen sold on day 110 by a clock a year ahead, and nobody plays until day 170. The next visit has the next number, so none is missing, and a sale of 60 days ago would count as today's.
  - **What it costs:** after a clock that was only a little ahead, a new sale is missing from the prices until now has reached its date.
  - **After the false date has passed** the piece takes it again, and counts for 30 days. The spec's exception 9 names that, and it stays.
  - **Lines 400 and 11857** of the book have a piece dated after now. What they differ in is named.
- **The order between visits.** Rust goes by the rows' numbers, which a visit gets anew when it is written again. Here the older visit comes first. No line of the book shows it: in five of `checked_listings` two visits were last seen at one moment, and there both orders are the same. Each case gets a test with an older visit written again after a younger one:
  - two visits last seen at one moment: the newest listings and the item's price (`reading.rs:309`, `:320`);
  - a name with two numbers or categories: which of them the page shows (`identity`). It is the lowest of `item.first` and the first row of a whole visit, and else the first look's.
- **An item without an offer, a look or a sum** can stay in `item`, when one picture misread a name. No question shows it. Rust has no such table.
- **An item can stand there twice,** once without its category, since a place or a description can name it first. Places and descriptions are asked by name and number alone. The category comes from rows, never from the first item of that name.
- **`earlier` gives only visits with a lower number,** as `previous` does, and none that is older than a summed up one. It costs more than a second hover: a piece that was hovered and has sold since gets its numbers from the earlier check. Without it, it has none, and its price goes into no group of equal pieces, unless the player points at the sold row.
- **A shop's visit before is never older than a summed up one.** Built in 6a; the condition is proven there, and why not by dates: that fails after one evening that was ahead (16 of 24 cases). **The case, asked here:** a shop is seen on days 22 and 50, and on day 82 the clock is behind by 60 days. On day 95 the visit of day 50 is summed up and that of day 22 is not. The shop seen again counts as new. The same with a visit of day 22 that a clock a year ahead has dated.
- **A damaged record costs itself alone,** below. In Rust some are an error for the whole question.

**The size** was measured in 6a with each visit written many times, as in play.

**For step 8, as before:** a visit that does not come over from an old store must not leave a missing number.

### A record that cannot be read

Stored records are read through `readable` in `store/before.ts` alone. Its question has no `limit` at its end: `newest_listings` has one within it. 6a's `readable` looked through 1,000 rows one by one at most, enough for one visit. A list of items or of a month's listings is longer, so now it halves what is refused, until each row at fault stands alone.

| Question | What a row that cannot be read means |
|---|---|
| `listings_of`, `checked_listings`, `own_listings` | the shop's rows of that item end there: neither that visit's nor those of one with a lower number are listed. Else an older price, or the dearer of two, would stand as the shop's price of today. Newer visits stay |
| `newest_listings`, `in_places`, `sales` | it is left out, and the others stay |
| a row with a bundle of 0 | it is left out everywhere: it has no price for one |
| a check in `checked_listings` | the listing counts as not hovered |
| `unnamed_of` | the row is left out; a world that is no text is none |
| `sold` | the whole visit is left out where any of its offers, places or checks cannot be read, as `recordOf` does when a visit is written. With one row less it could take a sale back, and the next visit would count it again |
| `earlier` | the list ends there, as at a missing number. Else an older check, which that visit spoke against, could stand on another piece. A wrong check is worse than a second hover |
| `items`, `identity` | a name that is no text is left out; a category that is none is "" |
| `worlds_of` | a damaged name counts as one more world (6a), and is not told. `worlds`, `newest_world`: left out |
| `counts`, `listing_count`, `last_seen` | only sound numbers are added or compared, in SQL |
| `had`, `own_had` | they ask only whether a row is there |

### A question that is refused

`Records` gets `ask(question)`. Nothing else notices "over" while nothing is waiting to be written. What it gives is either `{ asked: true, is }` with the answer, or `{ asked: false, why }`. So no caller can take a refusal for "nothing there": it has to look at `asked` before it gets at the answer.

| The kit says | What happens |
|---|---|
| "over" | not asked, and the store is opened again as after a write |
| "too long", "too much" | not asked, and no question is for 10 seconds |
| "full", "not saved" | nothing: they come from changes alone, and questions go on |
| any other | not asked, and the player's log says it once |
| the store is not open | not asked |

**The 10 seconds** are for the question with its values, not for all of its kind: one slow shop keeps no other from being asked.

**A question made of several** (`sold`, `checked_listings`, `sales` with `stacks_sold`) is one `ask`. If a part of it is refused, all of it is not asked.

**What each caller does with "not asked":**

| Question | Then |
|---|---|
| `earlier` for a visit | the visit is not marked as asked, and it is asked again |
| `newest_world` | the world that was known before stays |
| `worlds_of`, as a filter for prices or for the world of a shop | the whole question that needs it is not asked. It never means "fits every world" |
| `worlds_of`, while a picture is taken in (`known`) | none is known, as in Rust, and it is asked again at the next picture (step 10a) |
| `had`, for what is kept of an item | as "yes": what is kept is not trusted |
| `worlds`, `counts`, `last_seen`, `items`, `newest_listings`, `listing_count`, `own_listings`, `own_had` | the page says "cannot be read", and the panel shows a dash |

The callers come with steps 9 and 10a. Here the type holds them to it, and each of these lines is repeated there.

**The counters** go up with each write that is made, one for visits and one for looks. For each seller it is kept at which count a visit of theirs was written last, since several can have been since the page last looked. After "over" all counts as changed, since the file is an older one.

**What can still be wrong** with a damaged record:

- A visit or an offer whose seller, item or number is damaged belongs to nobody, and nobody can tell that it is missing. An older price then stands.
- The first visit that shows a piece sold is left out: the next one dates it, and a sale of more than 30 days ago can be in today's price.
- A title, a world or an "own" that is damaged and still of the right kind is taken as it is. One shop can then count twice, or for another world.

### Two mends in `store.ts`

Both were traced and then played on 2 January 2027 with a test that is not kept. Each gets its test first.

**A visit that was refused and dropped comes back after a later one** (`#wait`).

- **What happens:** the visit is in `#lost` and not in `#gone`. `Visits` gives the same visit again when the shop is looked into once more within 60 seconds. If the cause is gone by then, it is written after the visit between, with a higher number and an earlier start. Played: Seller B got 1, and Seller A, who was seen first, 2.
- **What it can cost:** handed in again by hand after a later visit of its own shop, it stored 4 sold pieces a second time. In play no way to that was found, since `Visits` goes on with a shop's visit and never gives an ended one again.
- **The mend:** a dropped visit without a record comes back, with all that was seen since, as long as no later visit of its own shop has a record. Else it stays lost. Its own shop is the one that `previous` compares it with, also where a world reads only later. Another shop's visit between does no harm: only the order within a shop counts. One that has a record is still written in its place, under its own number ("… is tried again" in `market-store.test.ts`).
- **Known, and left so:** a visit that was given up, since it took too long or too much and one behind it did not, stays lost in any case. What is seen later in the same visit is lost with it. **Proposed, and not built:** the same rule for both, where one that comes back has no three tries any more, but is passed over at its first refusal. Then it holds up those behind it for 10 seconds at most.
- **Found beside it:** a channel that is learned later takes a dropped visit off the lost ones, though nothing is stored of it. Only a visit, a note or a look may do that.

**After "over" a visit that was given up is queued again** (`#ends`).

- **What happens:** an earlier version of it was written and not saved, so it still stands in `#written`. `#ends` puts that back in the queue, past the guard in `#wait`. Two ends were played:
  - **It still takes too much:** everything behind it waits for three more tries, and it counts as lost twice. The log said 2 for 1.
  - **It can be written now:** its record stays "not finished", since its end never passes the guard. The shop's next visit is compared with an older one. Played: 4 sold pieces were stored twice, while the panel still said 1 lost.
- **Leaving it out is not enough:** the record that was ended for it is gone with the old database. For the own shop's opening the note would be missing, and the next part would be compared with the shop before.
- **The mend:** in its place goes a small entry "leave", which does `leaveVisit` on the new database and stands in `#written` until that is saved. It counts as nothing unsaved. Looks and channels of given up ones are left out. `#lost` has each once. Besides:
  - **Also without an earlier version:** where `leaveVisit` writes the note that the shop is being stocked, that note can be lost with the database, and then a new start would make up sales. So it has an entry too.
  - **It holds the visit's place,** in both lists. If the visit can be written after all, it is not put behind those that came later.
  - **Whether there is a record** is asked of the file that was opened, not of memory.
  - **That a record is ended** needs no entry: whoever opens the store ends all.
- **Tests:** the two ends above, with one sale, one lost, and nothing behind it waiting; and the own shop's opening given up, then "over", then sold from.

### Tests, in the order in which they are written

1. **The two mends,** and the channel.
2. **The player:** a question and a step of the page can come later; a step that changes something cannot.
3. **The book,** kind by kind in the order of the files: names, listings, sold pieces, earlier. `least` has the numbers above.
4. **Rules by hand,** by rows laid: every case above; a summed up day before and after for each question that asks a sum; a seller seen in two worlds, and one without.
5. **The Rust tests' successors:**

| Rust test | Successor |
|---|---|
| `reading.rs`: `what_the_store_remembers_is_what_a_new_one_reads` | by chance: after a new start and after "over" each question answers as before |
| `after_a_write_no_visit_older_than_a_week_is_read` | no question goes through all of `visit`, `offer`, `looked` or `slot`, by `explain query plan`, which the kit allows. `counts`, `listing_count` and `items` have to, as in Rust, which keeps them: whether that is needed here too, the time at the end of step 7 says |
| `an_older_database_gets_the_new_lists…`, `a_database_with_no_room_for_the_lists…` | none: there is one form of tables. Old files are 8's |
| `ten_drawings_with_nothing_changed…`, `each_change_builds_the_page_again` | 9. Here: the counters change with each write, and with nothing else |
| `unnamed_store.rs`: `a_look_is_written_and_written_again_and_read` | its reading; the writing is 6a's |
| `an_item_seen_only_in_looks_is_among_the_items` | the same |
| `a_world_that_is_no_text_is_none` | among the damaged values |
| `on_a_full_disk_the_old_prices_are_in_view…` | a full store still answers every question |
| `a_look_is_written_whole_or_not_at_all` | 6a |
| `an_item_s_page_says_that_the_seller_was_not_read` | 9 |
| `a_database_of_0_4_0…`, `a_file_with_a_part_of_the_tables…`, `a_file_without_the_indexes…` | 8 |
| `store.rs`: `a_damaged_number_makes_no_long_list` | among the damaged values: 2 to the power of 45 in each count |

6. **Damaged values:** the 13 of 6a in every column that a question reads, one at a time. No question throws, and the answers for other items are the same.
7. **A refused question,** by the table above.
8. **The comparison of step 2,** below; then questions by chance, and planted faults.

### Questions by chance

**10,000 steps** of `market-questions asked <seed> <how many> <file>`: the same runs as `written`, and after every step a few questions of every kind in the first table, for names, sellers and worlds that are there, and for one that is not. Answers are in the book's form, so the same file answers them.

- **With it:** looks without a name, a second world, throwing stars, hovers, a clock set back, a new start. Rust's records count as its own, as in `written`.
- **Two visits last seen at one moment** are compared with the book's rows put in order by visit. How many there were is told.
- **Not asked:** a summed up day, a store that refuses, an old store, damaged values, a piece dated in the future, a missing number. Rust has none of them, or has them otherwise. They are tested by hand.

### `tools/market-year.mjs`

`previous`, `earlier`, `had`, `counts` and `listing_count` could be asked only of Rust's own code in step 2, over the kept rows. **So here TypeScript answers the store's own kinds, 11 to 14.** It also answers 5, 5b, 6, 8 and 9 (your own last price, whether your shop had it, the items, the worlds, the newest listings): they put the sums and the whole visits together, and only tests by hand hold that otherwise. Prices stay with step 7, as it says, and so do its two planted look-backs. Should one of these need step 7's code, it waits for it, and "what came of it" says so.

- **How:** `market-same` writes these questions with Rust's answers over the old store, in the book's form, and says which exception would excuse each. `market-store-asked.ts` answers them from the new file.
- **What has to come out:** `older` is 0, from 397 in the whole comparison and 12 in `npm test`. Those become "nothing", and so exception 2: 23,573 and 376. Then `older` goes from `same.rs` and from the tool. The checksums of what these kinds excuse are written anew, once, with the reason.

### The ten planted faults

1. An item without an offer, a look or a sum is in the list of items.
2. The category is that of the first item with that name.
3. `counts` leaves out `total`.
4. Listings with 0 rows are listed.
5. `sold` asks only the visits since the look-back, and not an older one that saw the piece sold.
6. A sold piece that is dated after now counts in the prices.
7. A dropped visit comes back after a later one of its own shop, which has read no world.
8. `earlier` goes on past a missing number, or past a visit that cannot be read.
9. A look without a name counts for every world.
10. "over" at a question is told as an empty answer.

### Traps

- **One row that cannot be read** makes the kit refuse the whole answer. So no question asks past `readable`, and sums in SQL take sound numbers alone.
- **Sold pieces of one moment** keep their order: 11 of the 54 answers of `sold` have some, and 2 of 12 of `sales`. The sort is by time alone, and what stands before it decides.
- **`unnamed_of` gives a look the number below 0,** and no seller. Nothing may take it for a visit.
- **`visits_of` counts visits that are not finished,** `earlier` only finished ones.
- **A time is a number with a fraction.** The look-back is asked as it is, never as a whole day.

### What it must not touch

The kit, the tables, what `store/writing.ts` writes, `days.ts`, the books of 0.3, and what the Rust plugin does. If the book needs another table or index, that is said first: step 2's comparison would have to run again.

### In what order

Each is a commit, and passes its tests: (1) the two mends; (2) the player, `market-store-asked.ts`, and the seven kinds that were tried; (3) names; (4) listings and looks; (5) `earlier` and `had`; (6) sold pieces and sales; (7) `ask` and the counters; (8) damaged values and the plans of the questions; (9) questions by chance with their kept cases; (10) `market-year.mjs`; (11) planted faults, `CONTRIBUTING.md`, and what came of it.

### Done when

1,410 questions of the book are answered, and each that differs is named with its reason. 10,000 steps by chance have no difference that is not named. `older` is 0 and gone. Every Rust test above has its successor, the ten faults are noticed, and the checks pass.

## Steps 7 to 13, in outline

What each waits for stands in the table above, and the criteria that it covers in the one below.

### 7. Prices, and the cost to make; then the time

- **Files:** `prices.ts` (993), `verdict.ts` (393), `scrolling.ts` (232), `npc.ts` (49).
- **Book:** `market-store`: `values`, `low`, `item`, `checked` and their like, and the functions from `money` to `judge`. Questions by chance above all for words and means.
- **Rust tests:** `npc_price.rs`, `spot_values.rs`, `unnamed_prices.rs`.
- **Traps:** the mean needs `BigInt`: the plain sum was wrong in 140 of 702. Rust rounds half to even. Prices ask whole visits, and never the sums.
- **Then `tools/market-year.mjs` lets TypeScript answer too,** after summing up, against Rust before it, for the six days of step 2 (criterion 6). **Planted here:** a look-back that begins at a whole day; one that passes over the oldest whole day. The first has to change prices, the second the newest listings.
- **The time:** a small page of its own in `tests/browser/measure/`, 100 full shops not seen before, the year as step 2 sums it up, Chrome on the Mac and on the Windows PC: **35 ms at 95 of 100.** Above that 9, 10a and 10b do not begin. Statements and tables are changed first, and then step 2's comparison runs again.

### 8. Summing up, and the change of an old store

- **Files:** `store/summing.ts` (when `days.ts` is asked), `store/change-over.ts` after `trial/change-over.mjs`, `store/old-file.ts` after `store/opening.rs`. The setting `keep_visits_days` in the manifest.
- **Book:** the 13 `opening` of `market-store`, and the folder of 0.4.0 in `tests/from_0_4_0`.
- **Rust tests:** `opening.rs`.
- **Traps:** one database at a time, so reading and writing take turns. The old file is never written to: columns that it lacks are "not known". It is counted before anything new is written. Its 14 days are counted from a date kept in the new one. An end is tried after every statement.
- **A pause after each day** (2027-01-02), and a shop that opens meanwhile is served in between. In step 2, 325 days took 12 seconds without one.
- **A shop can be open while days are summed up.** Its visit was compared with an older one. If that one goes, the next write of the open visit finds nothing to compare with, and deletes sales that it has stored. Played: 10 on day 0, 6 on day 45, and the 4 that sold are gone. Step 8 needs a rule for it, and a test with this case.
- **After "full" at the hand-over the kit takes no change, not even a delete.** So summing up cannot make room in the open database. It has to close it, open it anew and remove rows first, as `docs/plugins.md` says. Meanwhile the visits that wait stay in memory (step 6a says how much that is).
- **What waits brings its places** when an old store comes over (the spec's section 7): every day with a visit whose number is higher than the lowest of those kept whole and not dated after now. Without the last words one early evening with a clock a year ahead makes nearly all old visits bring their places (195 of 200 in a played case, and not 40). `comeOver` in `plugins/test/market-new-form.ts` does it so.

### 9. The page and the card

- **First of all,** before 9 and 10a begin: a short commit with the page's types (`Told`, `Shop`, `ShopRow`, `NoShop`, `Why`, `Advice`, `Action`), and the world, with whether it is assumed, as a thing of its own.
- **Files:** `page.ts` and `page/` (2,035), and the button "Delete market records".
- **Book:** `market-store`: 683 `parts` and 217 steps of searching, turning and choosing.
- **Rust tests:** `pages.rs`, and the three of `spot_price.rs` about the page.
- **Traps:** the ids of what can be clicked are kept to the letter: what a player folded open goes by them. "Newest listings" ends at the oldest whole visit. `market-store` has nothing of what NPCs pay: only `market-played` shows that. The button deletes the old file first.

### 10a. Beside a shop, and the panel

- **Files:** `analyzer.ts` (819), `analyzer/shop.ts` (695), `labels.ts` (351), `checking.ts` (326), `known.ts` (38). Stand-ins that know nothing for the page, `window-name` and `to-sell`.
- **Book:** the functions `deal_colours` and `widths` of `market-visits`. `market-played` without "to sell" and "character info": panel and drawings on the game alone. Here `database` in `playBookInTurn` is first used with this plugin.
- **Rust tests:** `labels_follow.rs`, `buy_item_recordings.rs`, and the rest of `spot_price.rs`.
- **Traps:** each label names the row and the look it was made from, by `follows` and `read_at`. The plugin answers a state at once, and never waits for `saved()`. Drawings are of the book's order.
- **`known` must not throw.** `Visits.see` asks it in the middle of a picture, in which worlds a seller was seen.
  - **In Rust** (`analyzer.rs`, `step`) a store that fails there counts as "in none", and `see` goes on to its end. Where the database refused, nothing is lost. After another error, such as a damaged record, `step` returns it, and what `see` gave is dropped: a visit that ended with this picture is not written as ended.
  - **What follows from that in Rust:** the record of that visit stays "not finished" until the next start, and only finished ones are compared with. So the shop's next visit is compared with an older one, and can store sales again that the record has already. All this was read in the code, and not tried.
  - **Here** the function that 10a hands in catches the error, answers with none and remembers it. What `see` gives goes to the waiting visits first, and the error is dealt with after that. So no visit is lost. **This is a difference from Rust on purpose,** and `spec/the-move.md` names it.
  - **The case to test:** Seller B's shop, whose world is not known, is in sight. Seller A's comes at once after it, was seen a moment ago in a world that is known, and has none now, and the store fails at the question for its worlds. Seller B's visit is written as ended all the same, once the store takes it, and the error is told as any other. Then Seller B's shop is seen once more: it is compared with that visit, and no sale that the visit has is stored a second time.
  - If it throws all the same, `see` throws too, and the visits that it had ended are lost. The next picture goes on as usual (`market-visits-rules.test.ts`).
- **`toldLate`** gets every visit that is not saved yet, as step 6 says, and not only the queue of those to write.
- **What is handed to the checks and the hovers** is kept there as it is, and not copied. So nobody may change it afterwards. `market-visits-rules.test.ts` holds that for what a visit hands over. 10a does the same for the rows, parts, spots and stats that it hands over itself.

### 10b. "To sell" and "Character Info"

- **Files:** `to-sell.ts` (325), `analyzer/window-name.ts` (251), `analyzer/to-sell.ts` (139), in place of the stand-ins.
- **Book:** all of `market-played`, panel and drawings alone.
- **Rust tests:** `to_sell*.rs`, `character_info.rs`.
- **Traps:** nothing moves these lines, so they go in the very drawing that answers the first look without the window. "Character Info" stays for development mode alone.

### 11. The whole

- **Files:** the real page in `analyzer.ts`; `plugins/test/market-evenings.test.ts`; measurements in `tests/browser/measure/`; in Rust `write-played --long <first> <last> <file>`.
- **The long evenings by chance** begin with 60 days of made-up visits in the old tables. Every fifth leaves out states at random, never an event. Some end and start anew while a shop is open. They have a function of their own: one more random number in `evening(number)` of `chance.rs` makes other evenings of the 13 in `KEPT`.
- **Plays:** `market-played` and `market-refused` whole, by the sources and by the file that `build.mjs --waiting` builds; 1,000 long evenings; the owner's recordings of shops, in both versions.
- **Measured:** every limit of the move's section 4, and the records' 17 and 18, on the Mac and on the Windows PC.
- **Traps:** a recording gives whole frames, which never leave the data folder. States left out are the same for both versions. If a limit fails, step 12 waits for the owner.

### 12. The change-over

- **One commit:** `plugin.waiting.yaml` becomes `plugin.yaml`; `npm run build:plugins`; the lists of own plugins in `own.ts` and `own_plugins.rs`; everything that the lists' section 3 marks with 12. `leafpeek price` goes, if the owner agrees.
- **Before it:** the owner's own store in both versions (criterion 15), on their computer. Only counts leave it.
- **With it:** the texts of the records' step 5, the button, the privacy page of the site (`official-web-app/app/privacy/shared.tsx`). The legal drafts belong to the same change.
- **Right after it, by itself:** the page without the two empty panels (criterion 14).
- **Traps:** the Rust version stays built and tested, or there is no way back. Going online needs the owner's word.

### 13. The Rust version goes

- **When:** 7 days on the site, nobody had to go back, and every Rust test in the item's list has a successor or a reason.
- **One commit:** `rust/market`, its manifest, and what the lists' section 3 marks with 13.
- **Before it:** the item on the README's pictures, which needs this code.
- **Traps:** `tools/market-year.mjs` and `market-records.test.mjs` go too, since they ask Rust. Of `newer.rs` and `played/` some parts serve other books. This plugin's books of 0.3 can go later.

## Which step covers which criterion

| The move's | Step | The records' | Step |
|---|---|---|---|
| 1 | 3, whole in 11 | 1, 2 | 2, whole in 7 |
| 2, 3 | 3 to 10b | 3, 4 | 8, and 6 for what is stocked |
| 4, 5 | 11; 6 for the store alone | 5, 6 | 2 |
| 6 | 7, again in 11 | 7 to 12 | 8; due days in 2 |
| 7 | 8; the folder in 12 | 13 | 2; the page's worlds in 9 |
| 8, 9 | 10a, 10b | 14 | 8 |
| 10, 17 | 6 and 8, whole in 11 | 15 | 8; the button in 9 and 12 |
| 11 | 7 and 11 | 16 | 2 |
| 12, 13, 15 | 12 | 17, 18 | 11 |
| 14 | right after 12 | | |
| 16 | 13 | | |

## Documentation Sync

Done as one block at the end of the step that is named.

| Entry | Step | What |
|---|---|---|
| `docs/plugins.md` [Public-Plugin-API] | 1a | what is deleted is overwritten; a book with a database, `ahead` |
| `docs/release-notes/upcoming/2026-12-29-the-market-analyzer-is-written-with-the-plugin-kit.md` [User-Visible] | 1a, 12 | for authors at once; for players at 12: 40 days, the setting, the button, the message while records change |
| `CONTRIBUTING.md` [Development-Workflow] | 1b, 2, 3, 12, 13 | the new books and commands; where the plugin lies |
| `AGENTS.md` [Agent-Rules] | 12, 13 | which plugins are in TypeScript, if a line there says otherwise by then |
| `docs/design.md` [Design-Decision] | 1a, 8, 12 | the kit's rule on deleting; how records are kept; the plugin is outside the core |
| `docs/bundled-plugins.md` [Bundled-Plugins] | 12 | "Newest listings", the setting, the button |
| `docs/privacy.md` [Privacy] | 12 | how long sellers' names stay, and the old file's 14 days |
| `docs/for-developers.md` [Developer-CLI] | 12 | `leafpeek price` goes |
| `README.md` [Public-API], `docs/screenshots/` [Screenshots] | 12 | only if something there shows what changed |
| `docs/compatibility.md` [Compatibility] | 11, 12 | if a measured limit changes a mark |

**Capabilities:** `plugins/write-one` in 1a; `plugins/market-analyzer`, `tools/price`, the two of the official web app and the word `market-day-sum` in 12, as `capabilities.yaml` has them.

## Verification

What no test shows:

- **Whether a planted fault is fair,** and a reason "nobody can see it" true. Each step's reviewer reads that list.
- **Times and memory** in 7 and 11: measured by hand on both computers, with nothing else running.
- **The owner's own records** in 12: only the owner can do that.
- **How it plays:** the QA plan in the item's comments.
- **That nobody had to go back** before 13: reports, and the owner's word.
