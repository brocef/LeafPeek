# Spec: a failed write neither mixes nor loses shop visits

## Capability changes

`plugins/market-analyzer` changes in one point. A visit the database could not take is kept and written later, and the panel says so.

## Problem

Line numbers are those of commit a5bd55ab.

### Two shops under one number

`Store.write` gives a new visit its number at the insert (`store.py:204`). That is inside the transaction, before the commit. When a later
part of the write fails, SQLite takes the insert back, but the visit keeps the number. SQLite then gives the same number to the next shop.

Two things can follow. Both were reproduced:

- **One shop is lost.** The next shop is stored under the number, and then the first is written again. Its update replaces the other shop.
- **Both shops stand under one number.** The first shop is written again before another is stored. Its update finds no visit, so its rows
  are stored without one. The next new shop gets that number and its rows join them. They stay so until that shop is written again.

### Which real failures do it

Reproduced on a Mac with real databases, Python 3.14 and SQLite 3.54.1:

| Cause | Where it fails | Number wrongly kept |
|---|---|---|
| Another connection is reading | at the commit, after 5.4 s | yes |
| Another connection is writing | before the insert, after 5.4 s | no |
| Database full (SQLite's own page limit) | while inserting the rows | yes |
| Folder made read-only | before the insert | no |
| File made read-only while open | it does not fail | - |

A whole disk that is full was not tried. SQLite reports it with the same error as its page limit.

### A visit that ended is lost

`Visits.see` hands over an ended visit once (`visits.py:293`), and `Analyzer.step` writes it once (`main.py:154`). When that write fails:

- The visit is lost, unless the same shop is opened again within a minute.
- If it had been written while open, its record stays unfinished. `Store.previous` leaves out unfinished visits, so the shop's next visit is
  compared with an older one, and sales already recorded are counted a second time.
- When two visits are handed over together, the second is not tried either.

`Visits.see` also sets `written` before the write (`visits.py:347`), so an open visit is tried again only after 10 seconds.

The plugin goes on after the error: `Plugin.drawing` catches it and shows it on the panel for one drawing. Nothing says that a visit was lost.

### What is right already

`Store.changes` is raised only after the commit. A visit that already had a number keeps the right one.

## Goals

- A visit has a number only when the database holds it.
- A visit whose write failed because the database could not take it is written later, in its turn.
- The player can see that visits are waiting.

## Non-goals

- Changing or repairing stored data.
- The 5 seconds SQLite waits for a locked database at the first refusal, during which the plugin draws nothing.
- Keeping waiting visits when the plugin itself ends while the database still refuses them.
- An error that is not the database's refusal, such as a number too large to store. That visit is dropped, as today, so that it does not
  hold up every later one.

## Design

**The number.** A failed write leaves the visit's number as it was before, whatever the error.

**Waiting visits.** The Market Analyzer keeps a list of the visits still to write, oldest first.

- A visit leaves the list once it is written. A visit already in the list and handed over again takes its new place at the end.
- They are written in order, because a visit's sales come from the same shop's visit before it.
- After a refusal (`sqlite3.OperationalError`), nothing is tried for 10 seconds (`WRITE_EVERY`).
- What waits is tried again at the next drawing after that, whatever the picture shows: also while the same picture stands still, or a
  browser sends its last one again.
- Each try after a refusal waits for a lock 1 second at most (`Store.hurry`), since the plugin draws nothing meanwhile. Python's usual 5
  seconds hold again once a try has written what waited.
- An error that is not a refusal drops that visit only. The rest are written first, then the error is raised, so that it is shown.
- When the plugin ends, everything waiting is tried once more, up to the first refusal. The log says how many visits were not kept: those
  still waiting, and those dropped during the run. The host gives a plugin 2 seconds to end (`PATIENCE`, `host/plugins.py:63`), so a lock
  is then waited for 1 second at most too.

**On the panel.** While visits wait, a red row says how many, and why. The error itself still shows for one drawing and goes to the log.

**Could a stored database already hold it?**

- Rows without a visit can be found: their number is in `listings` but not in `visits`.
- A visit replaced by another cannot be noticed.
- Two shops under one number cannot be told from one shop with more rows.

Both databases in the owner's data folder were read, without changing them: 130 and 63 visits, no listing or sale without a visit.

**Other places.** Only `store.py` uses a database in LeafPeek, and `write` is its only method that changes both a record and an object.

## Acceptance criteria

1. With a second connection reading, a new shop's write fails at the commit and leaves `visit.number` None. Then another shop and the first
   one are written: two visits, each with its own rows.
2. The same when the database is full while the rows are inserted.
3. The same with the first shop written again before the other.
4. A visit that had a number keeps it through a failed write, and its earlier rows stay. Written again, it and another shop each have their own.
5. A shop that ended while the database was locked is stored once the database is free, as finished, without opening the shop again.
6. Such a shop's next visit counts only the sales since it, not those already recorded.
7. After a refusal no write is tried for 10 seconds, and the panel has a red row with how many visits wait. The row goes once they are kept,
   also while the picture stands still.
8. When the plugin ends, waiting visits are written. If the database still refuses, its file is closed and the log says how many were not kept.
9. An error that is not a refusal holds up no later visit, and loses none when the plugin ends. The log counts the visit it dropped.
10. After a refusal each try waits for a lock 1 second at most, and 5 seconds again once what waited is written.
11. A visit rejoined while it waits stays one visit, and the parts of the own shop are kept in order with their sales, as with no lock.

## Risks

- **Two waiting branches change the same files.** `identical-pages` changes `write`, and `row-values` changes `main.py`. The change to
  `write` is therefore one line, and both merges are tried.
- **Stops of the drawing.** While the database stays locked and visits wait, the drawing stops for about 1 second every 10, also with no
  shop open. Before this item it did not stop then, because the visit was lost.
- **Memory.** The list has no limit and grows while a database refuses for hours, by one small entry a visit. This is accepted.

## QA plan

Not posted as a comment, since the brief leaves comments to the orchestrator.

- **Scenario:** with made-up shops, lock the database, close a shop, free the database. The panel says a visit is waiting, then the visit is stored.
- **Expected:** nothing is missing or mixed. Prices and labels are as before.
- **Needed:** no game and no account; the tests do this with a real locked file.
- **Not tested:** a whole disk that is full, and Windows.
