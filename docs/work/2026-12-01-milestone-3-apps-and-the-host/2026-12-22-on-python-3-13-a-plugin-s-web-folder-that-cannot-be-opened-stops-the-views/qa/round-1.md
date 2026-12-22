---
verdict: accepted
judges: 1
---
# QA round 1

A bug fix, not a feature. Under the owner's standing rule, a non-feature item at qa is accepted for the owner.

**Checked by the orchestrator** with a real `leafpeek host-process` on Python 3.14 and two plugins whose permissions were taken away:

- a `web` folder that cannot be opened: views go on, the plugin has `own_page` false, one warning names it;
- a whole folder that cannot be opened: the other plugins are there, one error names the folder;
- the Market Analyzer still has its own page.

**Not tested:** the same on Python 3.13, where the fault was. The tests imitate it.
