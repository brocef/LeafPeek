# The Market Analyzer records again once a database that was locked at its start is free

## Capability changes

`plugins/market-analyzer`: what is seen while another program holds the database is kept and written later, also when that was so at the start.

## Problem

`Store.opened` (`leafpeek/plugins/market_analyzer/store.py`, line 357 of 3b51b9b1) takes a store in memory for every error but a damaged file, a lock too. After about 5 seconds of waiting the whole run is in memory, and lost at its end. A lock that begins later is waited out:
`Store._ask` refuses for 10 seconds at a time, and `Analyzer._write_all` keeps the visits until they can be written.

## Goals

- A lock at the start is waited out by the same means, with the same words on the panel.

## Non-goals

- A file that cannot be opened for another reason: it stays as it is, and the run is in memory.
- Shorter waiting at the start itself: the first try still waits 5 seconds.

## Design

For a lock (SQLite's codes BUSY and LOCKED), `Store.opened` gives a store that has no file yet. It refuses each read and write as a store does whose file was locked later. `_ask`, through which every read goes, then tries to open the file, at most every 10 seconds and with a wait of 1 second.
A write first asks for the lock, so that a large file is not read through at each try. When it opens, all is done as at a start, a damaged file set aside included, and the same store goes on with it. No visit is moved from one database to another, since none was written.

**What the file says at the start and is known only later:** which own shops were being stocked. The first visit of such a shop is its opening. If it was seen during the lock, it counts no sale against the last shop, and the shop is no longer taken as being stocked.

## Acceptance criteria

1. What is seen during the lock is written after it, in order, with the same records as without a lock, and compared with the visits from before.
2. This holds for a lock that only reads, one that writes, and an exclusive one.
3. The file is tried at most every 10 seconds while it is locked, and not again once it is open.
4. The panel says that the records cannot be read and what waits, and not "Until it stops".
5. A lock that ends just before the plugin does loses nothing. One that outlasts it is told in the log, and the file is unchanged.
6. A file that is found damaged after the lock is set aside. One that cannot be opened then leaves the run in memory, and the panel says so.
7. A shop that was being stocked before the start makes no false sale, and its later sales count.

## Risks

Each try holds up the drawing for up to a second or so, as after a later lock.
