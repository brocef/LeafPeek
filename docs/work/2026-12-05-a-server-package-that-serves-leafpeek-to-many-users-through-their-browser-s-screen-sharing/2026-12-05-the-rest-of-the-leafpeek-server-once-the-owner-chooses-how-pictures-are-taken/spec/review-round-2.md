# Review round 2 of the spec, 2026-12-22

Reviewed: the spec of commit 6066c7ab, by a reviewing agent (N1 to N20), Codex (K, by question) and the local model (D, E). The first two said NOT DONE, and found nothing
that blocks but the settings (K3). The orchestrator decided each finding; this was the last round. Numbers of children are the new ones: old child 6 is now 6 and 7, and
each later one is one higher.

## Accepted

| Finding | What changed |
|---|---|
| N1. A page that changes networks loses its place when the old connection ends | Only the end of the connection that last showed the number counts (section 8; criterion 19) |
| N2. A closed window chooser stops another computer, or holds a place unused | Another page's place is taken over only once a window is chosen; else the page gives the place up (section 6; criteria 17, 19) |
| N3. A running reader brings deleted data back | Deleting and "Bring data back" stop the reader first, without a save (section 9; criteria 15, 22) |
| N4. The mark for lost data is wrong with two accounts in one browser | One mark for each account's part (section 1; criterion 12) |
| N5. Question 2 hides how little "settings only" is, and its price | Both are in the question |
| N6. `font_set` must not follow the account | It stays in the browser. The account takes numbers and yes or no |
| N7. Three promises without a child | Criteria 29 (child 4), 30 (child 10) and 27 (child 19) |
| N8. The secret for sign-in names the data | A random key in the database, and the made-up address that both kinds of account have (section 9) |
| N9. Child 6 is too large | The share kit (6) and "Share the game" (7). Child 20 needs only the first |
| N10. No way for plugins' files into the later interface | They stay files until an item of their own moves them |
| N11, K6. "Opens the old data" came before saving exists | Child 9 meets that part of criterion 24 |
| N12. Conversion before a second format exists | Child 9 brings the number and the refusal; the first change brings the conversion (criterion 14) |
| N13, N14 | Two blockers removed; one sentence on children without criteria |
| K1. A page that comes back too late passes those in line | The same rule as for a new request. It reads on until the answer (section 8; criterion 18) |
| K2. "The game was cut off too" is false | Removed. The spec says that a playing player can lose the place |
| K3. Settings of two browsers can overwrite each other | Each on its own, with a mark until confirmed; the server decides on the first copy (section 9; criterion 16) |
| K4. "Bring data back" and newer files | It replaces, after a warning; newer files are refused; "Start with no data" asks again (section 9; criteria 14, 15) |
| K6. Criterion 11 promises more than the saving | Tested with small data, or against the last confirmed save. The longest wait is given: about 8 seconds |
| K7. A killed browser and a refused file are two cases | Criterion 12 has both |
| E. Trying again and again at the 200 MB limit | The page waits until the data are under it |

## Narrowed

- **K2, the still picture.** The game's picture moves all the time, so 15 minutes without a new one mean a hidden, minimised or still window. The rule stays, as an
  assumption that child 13 tests. Any new picture counts, however small its change.
- **N15, N16, N18, N19, N20 and K5** (handlers of a plugin's messages) go to the children's own specs, and are named under the children 5, 11, 12, 13 and 19.
  N17, which versions' files stay, was only a matter of words and is corrected.

## Rejected

- **D4.** "1 and 2 of 2" is right: it counts those who wait, not the places.
- **E1.** That a later arrival wins is meant.
- **E3.** The spec says already that an account's part is not locked.
- **E, the rest.** It takes the server's key for one kept in the browser, or repeats the spec.

## Found while correcting

- **An offered turn** would be lost by a closed chooser as well, and so would a place after a reload. So the page asks at the press only when the account has neither.
- **Child 4 needs child 2 itself,** now that child 3 no longer waits for it. **Child 5** has no blocker, since it can be tried with made-up files.
- **Defaults are not offered as a first copy,** or a browser where nothing was set would keep out another's real value.
- **The button that saves the logs** is in child 7, since the owner's first try needs it.
