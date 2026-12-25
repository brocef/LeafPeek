# Implement round 2

Branch `overlay-page`, on 2026-12-23: the mends after the security review of steps 1b and 2. `overlay-live` (`595bb9a1`) was merged first (`47080f10`), and building the web files again changed nothing.
Nothing was run on Windows.

## What was mended

The code is in `0f4fa7c8`. `leafpeek/host/page_link.py` changed, **which a person reviews**.

| | Mend | Where |
|---|---|---|
| A | One thread cuts the socket of each connection that has not proved itself 5 seconds after its beginning, and frees its place first. It is the only time limit before the proof; those of the package and of each message are gone | `PageLink._watch` |
| B | `null` on standard input clears the drawings again | `Connected._place` |
| C | `NaN`, `Infinity` and `1e999` end the connection. A view whose `scale`, `picture` or number of plugins is out of bounds is passed over, and logged once | `_number`, `fits` |
| D | A file of keys that is damaged or cannot be read is logged once in a run | `_Once` |
| E | Leftover temporary files with keys are deleted once the port is taken | `Keys.tidy` |
| F | Who can work out the lasting key stands in the spec and in the file | |
| G | `same` after `nothing` brings no old view back | `FromPage.heard` |
| | When the package stops accepting, the overlay logs it, closes the port and says so in its notice. A page that is connected still draws | `PageLink._serve` |

## Tests

- 1,197 tests near the change passed, and 1 was skipped, which needs Windows. Not the whole suite. The three files of the change ran five times more without a failure.
- **Seen failing:** the new tests failed against the code before the mends, but for those that only guard the new code. The mends were then taken out or changed one at a time, 15 ways, and each time a test failed. Two of them were noticed only after a
  test was added.
- The reviewer's script with four connections that ping and never read: the page joins 7, 15 and 30 seconds later, and closing takes no time.

## Open

- **On Windows:** whether cutting a socket wakes a thread that hangs while it sends. The place is free all the same, but closing the overlay would wait for that thread.
  `test_who_never_reads_the_answers_is_out_in_time_and_the_page_joins` shows it.
- **A program that comes back each time it is cut** can still take the four places before the page does (spec, section 3, "What this cannot stop").
- **An overlay at another port** (`--port`, for tests) uses the same file of keys. If it saves a key in the moment in which a second one starts, its temporary file can be deleted. It then says that the key was not saved, and the code still works.
