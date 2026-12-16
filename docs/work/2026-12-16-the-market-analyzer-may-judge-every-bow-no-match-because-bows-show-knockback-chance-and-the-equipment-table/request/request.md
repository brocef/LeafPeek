Found in the bold12 spec review, round 2 (2026-12-16); not yet reproduced.

Bows show a "Knockback Chance: 20%" line in their descriptions. The equipment table leaves knockback out on purpose (`NOT_STATS` in leafpeek/tools/tables.py:64), so the table's stats for a bow have no knockback. The reviewer reports that the Market Analyzer's `verdict.judge` then finds the description's stats don't match the table's and returns NO_MATCH for every bow.

Asked:
- Confirm with a test built from a bow's description (Mac readings, or a drawn description).
- If confirmed, have the verdict ignore stats that the table leaves out (knockback, and check attack speed and recovery the same way), or keep knockback in the table; say which and why.
