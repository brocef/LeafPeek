---
verdict: accepted
judges: 2
---

# Review, round 2

**Who reviewed:** the session that leads the work read all that round 2 changed. Codex, which only read, looked at its own points of round 1 once more: all mended, nothing new. The separate agent of round 1 was not asked again.

## The points of round 1

1. **One program collects into a folder:** `docs/recordings.md` says it, and it matches the lock's code.
2. **Answers for an earlier run:** only the request's number ends a wait, as in the code.
3. **The two capabilities** are true of `npm run dev` too.
4. **A held answer** has its number before the site is asked.
5. **The measurement** closes an open step first, and holds the longest step of all against the limit: at most 17.4 ms longer on Windows, of 50.

The smaller points are done. With `--plain` the overlay's views are looked at as well.

## Criteria

- **18 is met now.** All others stand as in round 1.
- **13:** measured on Windows alone.
- **17:** whole runs of 8fe327d79, 0 failed in each:

| | Mac | Windows |
|---|---|---|
| `npm test`, and Node's | 2,115 and 121 | 2,115 and 117 |
| The site's `npm test` | 1,195 | 1,184 |
| The site's `test:full` | 139, 622, 172 and 10 | 56, 619, 167 and 9 |
| The browser suite | 200 | 181 |
| `cargo dev test` | 1,922, at 34e51f268, whose Rust is the same | 1,891 |

What was left out is mostly Firefox, WebKit and other systems' own tests. On Windows the site's browser parts ran in Edge through a change that is not committed.

## For QA

A feature for whoever develops LeafPeek, so it waits for the owner: start `npm run dev` in `official-web-app/`, share the game, save one capture and one report from the panel, and see them in the data folder.
