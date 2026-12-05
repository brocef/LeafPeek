---
verdict: accepted
judges: 1
---
# Review round 1: `leafpeek host-process`

Reviewed by two read-only `adversarial-code-reviewer` agents, which did not write the code. Both ran the real
command in scratch scripts and changed nothing in the repository.

## Criteria

1. Met: `test_pictures_in_views_out_and_a_clean_end` gets a view with the picture's size and **Start session**.
2. Met: the click gives a later view with **Pause** and **End**.
3. Met: `G` for `debugger` answers with its id and an HTML page; an unknown plugin gets a problem.
4. Met: a non-PNG `P` and a refused `M` each give one `E`, and the process goes on.
5. Met: closing the input ends it within 3 seconds with 0, and `current.json` is written.
6. Met: a 100 MB declared message ends it with 2.
7. Met: check-rules, the suite (575 passed) and `tcw validate`; `docs/displays.md` describes the messages.

## Findings and what was done

- Accepted and fixed (first pass): NaN in a `G` id, and deeply nested JSON, crashed the process with exit 1; a reader
  that went away left it running without views and ending with 1; an unreadable plugin page ended it with 2 and no
  answer; `KINDS_IN` and a log line that could never appear were removed; the documentation of `E` was corrected.
- Accepted and fixed (second pass): `1e999`, and JSON that can be read but not written back, still crashed it;
  SIGTERM or the views thread's SIGINT arriving outside the read could kill it during `host.stop()`. Signals now
  interrupt only the wait for input, and are ignored once stopping is done (that last part was found by the suite
  under load, as exit −15).
- Answered: the LeafPeek server ends a host process by closing its input; SIGTERM is now safe as well.
- Left as documented: a parent that closes the input but stops reading the output can make the process wait forever;
  on Windows a reader that goes away is noticed only when the input closes.
