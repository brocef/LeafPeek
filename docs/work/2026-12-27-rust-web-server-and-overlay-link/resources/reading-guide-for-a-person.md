# Reading guide: the overlay's connection with a page (Rust)

For commit `6bd762cb9`, first pushed to `origin/rust-next-link-mend`. File names without a folder are in `rust/server/src/`; `link.rs` is `rust/server/tests/link.rs`.

**One true fault was found after this guide was first written, and is mended.** Two weak points to judge are at the end of section 3.

**What changed since the first version of this guide** (commit `573910452`), and nothing else in the four files:

1. **A connection that fails is read to its end in another way** (`wire.rs:158`, `181`, `203`). After a message above 1 MB, the package `tungstenite` could
   be asked to go on in the middle of that message with no room left. A build for developers then stopped the connection's thread, and the page might
   not hear why its connection ended. Now, once the package has given an error, it is not used again: what still comes is read and thrown away, for one
   second at most, as before.
2. **A connection that ended before the overlay took it does not end the listening** (`page_link.rs:333`, `498`). Up to 100 such errors in a row are
   passed over. One more, or any other error, still counts as a failed port.
3. **Two rules at a joining have a test now:** nobody joins once the five seconds are over, or while the overlay closes (`page_link.rs:435`). The code there is
   the same.

## 1. What this part does

1. The overlay listens on port 8773 of this computer for the one web page whose readings it draws; each connection is counted, and has five seconds to prove itself (`page_link.rs:359`).
2. It sends a browser's request, and anything not from the page's exact address gets "403, Not allowed" (`handshake.rs:71`).
3. The page greets with random bytes `n`; the overlay answers with its own random bytes `m` and a proof that it knows the secret, which is a one-time code or a lasting key (`page_link.rs:417`).
4. The page checks that proof and sends its own; the overlay compares it, and after a code first saves the new key.
5. The overlay says "joined", and only from then on are the page's views drawn (`page_link.rs:433`, `470`).

## 2. What must hold

I broke each rule in a copy, and the tests named here failed. (The copy was of `cca25bcb9`, before the changes named above. The new tests were tried in the same way, at this commit. That the listening truly uses the rule for lost connections, `page_link.rs:334`, is held by no test: the check for warnings, which every full run makes, refuses a rule that nobody uses.)

| | Rule | Held at | Test in `link.rs` |
|---|---|---|---|
| 1 | Only this computer can connect | `page_link.rs:268` | `it_listens_on_this_computer_alone` |
| 2 | Only the page's exact address gets past the request | `handshake.rs:90` | `only_the_page_itself_gets_a_connection`; for the path, the answer book `rust/books/server.jsonl` |
| 3 | Without a right proof nothing is drawn or kept, and the answer does not tell whether a secret exists | `page_link.rs:421`, `425` | `a_wrong_proof_ends_the_connection_and_is_logged_once_without_it`, `a_wrong_greeting_gets_no_answer_and_who_has_no_secret_learns_nothing` |
| 4 | A proof fits one connection, one port and one maker | `secrets.rs:68`, `page_link.rs:419` | `the_overlay_s_random_bytes_are_new_each_time`, `a_wrong_proof_…` |
| 5 | A code works once and for ten minutes, also if it ends during a joining | `secrets.rs:89`, `page_link.rs:438`, `454` | `a_code_works_once_and_not_after_10_minutes`, `a_code_that_became_too_old_or_was_used_after_the_greeting_joins_nobody` |
| 6 | Whoever proves nothing is out after 5 seconds; at most 4 such at once | `wire.rs:59`, `65`, `page_link.rs:361`, `435` | `who_proves_nothing_in_time_is_out_whatever_it_did`, `nobody_joins_too_late_or_while_the_overlay_closes` (in `page_link/tests.rs`), `only_four_at_once_may_have_proved_nothing` |
| 7 | One page at a time, the last to prove itself; the earlier one is no longer heard | `page_link.rs:459`, `473`, `487` | `the_page_that_joins_last_takes_over_and_the_first_is_told` |
| 8 | The key is saved before "joined", readable by the player alone (on a Mac), and other pages' keys stay | `page_link.rs:449`, `secrets.rs:167`, `191` | `a_file_of_keys_that_cannot_be_read_is_not_written_over_and_joins_nobody`, `only_the_player_can_read_the_keys_and_those_of_other_pages_stay` |

## 3. Ten places to read, in this order

**417 lines of the 1,091** in the four files, comments included. The tests are another 972 lines.

Four Rust habits first. `None` means "no value", and a `?` at the end of a line means "if this failed or is `None`, leave the function now". `let … else { return }` does the same in the open. A lock (`Mutex`, taken here with `held(…)`) lets one thread at a time at some data, until the variable that holds it goes away. `Drop` is code that runs by itself when a value goes away.

1. **Taking the port,** `page_link.rs:266-275` (10 lines). Look for `HERE`, which is 127.0.0.1. Wrong: any other address, or one that a caller can choose.
2. **The request,** `handshake.rs:70-97` and `135-138` (32). `Host` and `Origin` are compared as whole lists, so a second `Origin` header is refused too. Wrong: a comparison by beginning or part, only the first header looked at, or an answer that says why.
3. **Counting, and reading the request,** `page_link.rs:358-407` (50). The connection is counted before anything is read. Wrong: a way to be served uncounted, or to go on after `NotAllowed`.
4. **Time limits,** `wire.rs:57-106` (50). Every read and write first asks `left()`. Wrong: a wait without it, or `stays()` called anywhere but in `join`.
5. **The proofs,** `page_link.rs:409-430` (22). Without a secret, random bytes take its place, so the greeting looks the same. Wrong: anything sent, told or kept before line 425, beyond the greeting itself.
6. **What a proof is made of, and the code,** `secrets.rs:46-49` and `65-94` (34). `n` must be exactly 43 permitted letters, so it cannot add a line of its own. Wrong: a missing part (maker, address, port, `n`, `m`), or a code that can become unused again.
7. **Joining,** `page_link.rs:432-467` (36). The lock is held throughout. The order is: time, secret asked again, number, key saved, code used up, "joined", old page replaced. Wrong: "joined" before the key is saved, or a code used up by a failed joining.
8. **What a page may say,** `page_link.rs:469-495` and `77-90` (41). Wrong: a message acted on before `is_current` is asked, or a view passed on without `fits`.
9. **The file of keys,** `secrets.rs:142-172` and `185-196` (43). A file that is there but cannot be read is an error, not an empty list. Wrong: other pages' keys lost, or a key in a log line.
10. **The end,** `page_link.rs:304-348` and `497-507`, and `wire.rs:119-128` and `179-211` (99). `wire.rs:119` sets the one second that a connection has left once its end was said. Wrong: a page that can still join after `closing`, something told after `close`, an error that `taken` passes over without end, or a call of `self.socket` once `failed` is true.

**To judge; none lets anybody in:**

- **A local program can keep the page out** by taking the four places again and again. The five seconds end each connection, not the program. Python is the same.
- **An error of the port itself still ends the listening for good** (`page_link.rs:334`), and the overlay asks to be restarted. So does the 101st lost connection in a row, which a local program might bring about where the system reports such connections. LeafPeek's page server tries again without end instead. On this Mac, a connection reset before it was taken caused no error; the test gives the errors by hand, and Windows has not been tried with a real one.

**Outside these files, but relied on:** `sha256.rs:46-56` (the proof's arithmetic and comparison), `sending.rs:12` (timed writing), `quiet_server.rs:144` (taking the port), and on Windows `listen_alone`. The rule that a person reviews each change names none of them. The design also asks for a person's review of the WebSocket package, now `tungstenite` 0.30; this guide does not cover it. The project's rules for agents (`CLAUDE.md`) still name only Python's file, `page_link.py`; the lines that add these four files are proposed and wait for the owner.

## 4. What differs from Python, and why

- **The browser's request is taken apart by LeafPeek's own code** (`handshake.rs`). In Python the package `websockets` did it. This is the newest code here, so place 2 deserves the most time.
- **No watching thread cuts late connections.** Each connection asks for its own time left whenever it waits, so there is less to keep in step.
- **SHA-256 and the comparison are LeafPeek's own** instead of Python's library. The answer book compares the proofs with Python's.
- **The current page has a lock of its own** (`page_link.rs:223`), so sending never waits for a slow disk or drawing.
- **A connection lost before it was taken is passed over** (`page_link.rs:498`). In Python the first such error ends the listening.
- **`close` waits for the connections' threads,** about 4 seconds at most, and then nothing more is told.

## 5. The reviewer's word

Commit read: `____________`  Name and date: `____________`

- [ ] **Approve.**
- [ ] **Approve after these changes:** ______________________________
- [ ] **Not approved, because:** ______________________________
