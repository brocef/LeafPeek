---
verdict: accepted
judges: 1
---

# Review round 1

23 December 2026, after the merge. A separate reviewer that did not write the code read 63ad4645 and the later commits to the same file. The orchestrating session wrote this round.

## Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| 1, the five names in both kinds of shop and as a description's name | Met | `tests/test_curly_apostrophe.py`. The reviewer also ran the five through the whole description reader in both font sets: right name and ID each time |
| 2, one reading for a straight apostrophe, as before | Met | All 262 item names with an apostrophe read as before, in both font sets |
| 3, the real row | Met | Its picture is in `tests/fixtures/windows/`, and it reads in `tests/test_windows_fonts.py` |

- **No wrong item:** of about 3,700 damaged rows per font set, the wider letter gave one new reading in each, and it was the right name.
- **Prices and counts** cannot change: their patterns refuse an apostrophe.
- **Time:** a line that does not read takes 0.45 ms where it took 0.22 ms. Readings are kept, so this comes only when a row changes.
- **Tests:** 15 fail without the change. The test files pass.

## Findings, both small

1. **The description's width** rests on the report from the Windows PC; the repository has a real picture of the shop row alone. If it is wrong, those five descriptions stay unread, and no other name is affected. Left as it is.
2. **The description test** covers only the search for letters. The reviewer's own run of the whole reader closes the gap for now.

## Not checked

How the Mac's game draws this letter. Gain messages are not mended, as the spec says.

**Capabilities:** none declared, none changed.
