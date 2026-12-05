# Plan: `leafpeek host-process`

1. Create `leafpeek/host/process.py`: reading and writing messages, the loop that sends views, and `COMMAND`.
   Add it to `leafpeek/cli.py`. Done when `tests/test_host_process.py` (criteria 1 to 6) passes.
2. Records: the capability `host/process` (Supported) and the taxonomy term `host-process`; a section "A host in a
   process of its own" in `docs/displays.md` with the table of messages. Done when `tcw validate`, `check-rules` and
   the whole suite pass (criterion 7).
3. Drive it by hand with a recorded picture (QA plan).

## Documentation Sync

No entries declared; `docs/displays.md` in step 2.

## Verification

Use from the LeafPeek server waits for the held parts.
