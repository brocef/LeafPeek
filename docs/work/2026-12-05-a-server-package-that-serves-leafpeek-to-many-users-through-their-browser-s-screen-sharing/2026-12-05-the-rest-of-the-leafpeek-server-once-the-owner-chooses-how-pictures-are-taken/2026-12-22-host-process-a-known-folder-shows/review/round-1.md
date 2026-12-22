---
verdict: rejected
judges: 1
---

# Review round 1

**Who reviewed:** an independent, read-only reviewer who ran the code on many made-up texts, and the orchestrator, who read the change and reproduced findings 1 to 3. The full run was stopped, since the code changes again.

**None of these is new: main shows the same texts.** But the documents of this change promise that they are found.

## To fix

1. **Serious: a folder with plain slashes and a code right after it stays.** `https://a.b/?q=%22/data/accounts/17%22` and, in a plugin's text, `/data/accounts/17%20now`. Python's `quote` writes this by default. The ending is
   judged in the raw text, where `%22` looks like more of the name. The reviewer's way: a coded letter right after the folder counts as hidden by a code too, and the copy's ending decides. `/data/accounts/17%30` is
   another folder (`170`) and must stay.
2. **Medium, Windows: a part that starts with a, b, e, f, n, r, t, v or 0 is read as a code.** Folder `D:\apps\bob`: `"\u300cD:\\apps\\bob\\x"` stays in a plugin's text. The reviewer's way: also search a copy in which the
   one-letter codes stay as they are.
3. **Low: a folder with a plain `&`, `+`, `#`, `;` or `=` in its name, in an address.** Folder `/srv/a&b`: `%22/srv/a&b/z%22` stays. The reviewer's way: search the undivided copy too.
4. **Low: an `input`'s `value` is cleaned,** so a player who submits it untouched sends the plugin `<folder>/x`. Say so in `docs/plugins.md`.

## No defect found

- Nothing that main hides became visible (150,000 texts); no text without a folder changed (60,000).
- Threads and restarts; ids, tones and numbers in a panel; only the cleaned drawing reaches a view.
- **Time**, processor time with other work alongside: 12 ms for 2,000 letters, 130 ms for 40,000, 117 ms for the slowest panel found. More copies cost more: measure these again.
