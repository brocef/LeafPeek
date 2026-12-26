# Implement round 2

Two findings of the code review, mended on `no-niadb`:

- **The guard found only the site's name.** The same numbers in a file of another name passed. It now also holds the exact list of tables, each of which must have its source named in `docs/game-data.md`. Tried: a `links.json` beside the tables turns it red.
- **The credit line** called OSMS's pages CC BY 4.0. That licence covers its data alone, and the line says so now.

The unfinished Party Quester request names figures by the owner's own description and links to guides, which are allowed. It has a comment with the decision.
