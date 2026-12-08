---
verdict: rejected
judges: 1
---

# Review, round 1

Reviewed by a separate read-only agent (tcw:reviewer). It ran the plugin tests (39 passed), the full suite (1053
passed, 4 skipped), check-rules (clean) and tcw validate (0 errors), and its own scripts.

Criteria 1-9 and 11-12: met, with the tests named in the round. Criterion 10: met in substance: `run --page` uses the
same `serve` as `browser-app` and `examples/web_page.py`, through which the page was looked at; neither command was
run, and the round kept no screenshot.

Rejected for one finding belonging to this change, reproduced: a visit left open by a crash (the host restarts a
plugin that crashes or hangs, and a killed process skips `on_end`) has already written its sales, but `previous` only
takes finished visits, so the next visit is compared with the one before and the same sales are written twice.

Also belonging to this change: the round should say that sold rows and stock drops are combined by taking the larger
(undercounting when a stack drops and a different one sells out between visits), and how criterion 10 was checked;
the page address printed twice; a sentence in docs/plugins.md whose "It" now meant `leafpeek run`.

Needing the spec or another part: a later visit that does not scroll to every stack of an item at one price records
the unseen stacks as sold; shop identity by seller only in `prices`, and visits ending if the server reading flickers,
both mattering only once the server is read; the spec's example seller was the owner's own character.
