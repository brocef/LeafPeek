---
verdict: rejected
judges: 2
---

# Review round 2

A fresh review of 8490a5ab. This page lists its findings, as the orchestrator passed them on, and what was done in implement round 3. The orchestrator did not accept the change until the first of them was mended.

## Findings

1. **A name can still be cut short.** The check after a further look's name saw only ink up to 130 off the name's colour. Under a stronger glow, a hand or another window the next word was not seen, and "Orange" was taken of "Orange Striped Trainer", or "Dark Avenger (F)" without its gender. Among drawn names the review counted these as newly wrong: 91 of 57,456 (Mac's letters, exact), 40 of 29,700 (Windows letters, exact), 23 of 26,502 and 26 of 32,645 (from a browser). *Done:* the check now asks for the box's own colour after the name, and nothing else. The limit of 130 and its two forms for a browser are gone.
2. **The orange half of that check is needless,** since an orange name is only taken with its closing "(+N)". *Done, and found the same:* an orange name is not checked at all.
3. **An old fault:** a box with fewer than 13 rows left in the picture raised a ValueError in the letter search, on main too. *Done:* its name is unread, with `letters_unread`.

## Left as it is

- What hides the next word can have the box's own colour, as under a strong dark glow. Then the shorter name is still taken: 20 of 213,182 drawn names (implement round 3).
- A name cut in exact colours, in the first look, is the new item's, `2026-12-25-descriptions-a-name-cut-at-a-word-by-the-picture-s-edge-or-another-window-reads-as-a-shorter-item`.
