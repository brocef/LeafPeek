---
verdict: rejected
judges: 1
---

# Review round 1

Two reviews of 1250981c. This page lists their findings, as the orchestrator passed them on, and what was done in implement round 2. The orchestrator did not accept the change until these were mended.

## Findings

1. **Crescent Polearm has another cause than a glow.** The tip of its picture is drawn solid under the letters, and two white pixels counted as ink. *Done:* a further look leaves out what is loose under the letters.
2. **A name can be cut short to another table name.** "Orange Striped Trainer" with a faint glow from "Striped" on gave "Orange". *Done:* a name of the tables is looked at again where near-coloured pixels stand in it or just after it.
3. **The second look can itself give the shorter name,** under two strengths of glow. *Done:* it takes no name that ink under a stronger glow follows.
4. **A test passed with the shortcut that it was for removed.** *Done:* it now counts the looks. Its old picture stays as a test that the first answer stands.
5. **design.md and the capability's gap** did not say that a stronger glow can leave a wrong text. *Done.*
6. **design.md** gave 25 as the limit for orange from a browser. It is 10. *Done.*
7. **The request and the spec** left Crescent Polearm's cause open. *Done:* both name it.
8. **An old fault:** a name cut at a word by the picture's edge or another window reads as a shorter item. *A new item,* `2026-12-25-descriptions-a-name-cut-at-a-word-by-the-picture-s-edge-or-another-window-reads-as-a-shorter-item`. The further looks refuse such a name at the picture's edge already.

## Left as it is

- With the first word in exact white and the rest under a strong glow, the first look still gives the shorter name, as on main. The new item names it.
