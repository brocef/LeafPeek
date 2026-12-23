# Review round 1 of the spec, 2026-12-22

Reviewed: the spec of commit aa7df362, by a reviewing agent (R1 to R20), Codex (C, by question) and the local model (B). The first two said NOT DONE. The orchestrator checked and decided each finding;
the spec was then corrected. Numbers of sections, criteria and children are those of the spec after this round
(commit 6066c7ab); the second round split child 6, so each later child is now one higher.

## Accepted

| Finding | What changed |
|---|---|
| R1. A click between pages asks the server, tells it plugins' names, and can end the share | Pages change in the browser alone, route after `#` (section 2; criteria 5, 24) |
| R2. The window chooser cannot wait for the reader's download | It opens on the first press; place and reader come meanwhile (section 6; criterion 3) |
| R5. The closed frame could send data in requests for our own files | It gets no address, only `blob:` (section 10; criterion 26) |
| R6, B4. Going back to an older version locks players out of their data | A number for the format, and what each side does (section 9; criterion 14) |
| R7, C3. Places could be held for ever, or be freed by an old page | Five states in one table, a number for each holder, restarts, a check that the browser answers (section 8; criteria 17 to 20) |
| R8, R13, C7. Criteria without figures, or against the design | Figures, what is on the screen, a log line that measures, new criteria |
| R9. Child 1 waited for the whole faster reader | The repair of `Finder.near` is child 1 by itself |
| R10, C1. `Plugin.receive()` is not enough | Section 3 lists what is missing, `os.link` too |
| R11. Backups, totals and the picture's address were missing from the privacy table | Added; the address is no longer stored |
| R12. Nobody gave out the older version's files | A Docker volume that the proxy serves; a route in development (section 4) |
| R14 to R17 | Start without plugins; a button that empties the browser; each function looked for where it is used; backups and upgrades in the operators' guide |
| R18. Our own OpenCV build held up the opening | After it (child 16); section 4 says what the LGPL asks until then |
| R19, R20 | A try on an ordinary laptop at the stop after child 8; the owner's tools go to the public server item |
| B1. The browser can delete data without a word | A cookie remembers that there were data, and the page says so |

## Narrowed

| Finding | Decision |
|---|---|
| C3. A page without a connection cannot be stopped | True, and it harms nobody. The promises hold for connected pages; no permission that expires |
| C4. A save could catch SQLite half-way | Not when nothing else runs during it and no transaction stays open between messages. That rule is stated and tested |
| C4. "Use it here" could load old data | The lock is held until the last save is confirmed. If the old tab is silent, the player closes it |
| C4. Saves grow with the data | Measured: 190 ms at 50 MB. The wait between saves grows with them |
| C5. Page and reader share an origin (address, storage and cookies) | They stay one trusted program of LeafPeek's own. Strangers' code stays in the frame |
| C6. "At most two thirds of a core" is not kept in every moment | It is an aim for steady reading |
| C8. Own plugins come after the opening, yet "from the start" | "From the start" meant the frame. The criteria that come later are marked |
| C8. Children 6 and 8 were too large | Split: saving, the file, places, the record of use |

## Rejected

| Finding | Why |
|---|---|
| B (C1). Choose the window only when the reader is loaded | Chrome refuses the chooser 5 seconds after a press |
| B (A1 to A3). "No defect" in host, places and messages | The other two reviews show defects there |
| B3. A UI part could carry data to the server | UI parts go to the page, never to the server |
| B5. A criterion that the reader can load its files | Criterion 3 fails if it cannot |

## Settled, or with the owner

- **Settled:** code, tables and item pictures may be given out, since the repository is public. The record of use is kept for 90 days, then as totals that name nobody.
- **R4, the overlay:** not dropped. Child 21 connects it to the page on the same computer, without our server.
- **With the owner:** kept pictures (question 1), and which of LeafPeek's own data may lie in Postgres (R3, question 2).

## Found while correcting

- **The name of the data in the browser** is computed from the Discord id with the server's secret, in place of a random one that is stored. So it is the same after going back to a backup, and nothing has to explain a lost one.
- **One save is one transaction, with an exception:** Emscripten's code stores the other files when a single one is refused.
- **`os.link` always fails in Pyodide,** so setting a damaged file aside needs another way there.
- **A closed frame can load another address into itself,** and only running plugins in workers alone prevents that.
- **Settings are numbers, yes or no, and fixed words,** so their address needs no free text. That makes question 2 easier to square with goal 2.
