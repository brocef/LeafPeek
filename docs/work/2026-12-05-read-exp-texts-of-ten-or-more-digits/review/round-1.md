---
verdict: accepted
judges: 1
---

# Review round 1: EXP texts that run into the EXP bar's frame

**Who reviewed:** an adversarial code reviewer on the Mac that did not write the code (read-only; it ran
tests/test_status_bar.py, 152 passed). Codex had reached its usage limit. The plan had two reviews before implementation
(the Mac adversarial spec reviewer and the Windows session's reviewer, which measured the frame on 14 Windows recordings).

- The reader is unchanged: status_bar.py differs only in number_ink's docstring.
- The tests check the criteria: the sweep in both font sets draws with each set's numbers; a text ending by column 98 reads
  exactly, one from 104 is refused as unreadable, none ends between; the frame is kept in the test pictures; eleven texts in
  four kinds of browser picture. The three deliberate breaks in implement round 1 each fail a test, traced against the code.
- The two texts added to the sweep by hand (977,470 and 99,999,999) are right: the sweep's scheme cannot make them.
- Design 6.5 and the docstring credit EXP per level to the reference table and the level-57 boundary to its CHANGELOG.
- Fixed after review: the browser test also checks the format value. Wording note kept: "812 texts" are 812 cases, 758
  different texts. No commit carries a co-authoring line. Mac whole suite: 2525 passed, 45 skipped.

## Verdict

Accepted.
