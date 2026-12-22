---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only agent that did not write the code, at a1a7c83b: NOT DONE. The orchestrator read the code, decided on the findings and wrote this round. It wrote none of the code.

**What holds:** in 1,500 random sequences with and without locks (rejoined visits, the own shop, price changes, three kinds of lock) visits, listings, sales and earlier prices were identical once the lock ended. The old code differed in 192 of 200. With no failure the writes are the same as before.

## What implement must do

1. **At exit, one visit that can never be stored loses the good ones behind it** (`main.py`, `close` and `_write_all`). Reproduced: an `OverflowError` leaves the loop. Criterion 9 is not met there. Go on after an error that is not a refusal, and count every visit lost in the log's line.
2. **Nothing is tried again while the same picture repeats** (`main.py`, `step`). Reproduced: with a browser's still picture, a visit still waited 60 seconds after the database was free, while the panel said "trying again every 10 seconds". Try what waits before that return too.
3. **A locked database stops the drawing more often than before:** two stops of 5.5 seconds in 36 seconds with no shop open, where the old code had none. After the first refusal, let each new try wait 1 second at most, and go back to the usual wait once a write is taken. Correct the spec where it says otherwise.
4. **Tests** for points 1 to 3, for a visit rejoined while it waits, and for the parts of the own shop.

The list has no limit. Accepted: one small entry a visit, and the spec says so.
