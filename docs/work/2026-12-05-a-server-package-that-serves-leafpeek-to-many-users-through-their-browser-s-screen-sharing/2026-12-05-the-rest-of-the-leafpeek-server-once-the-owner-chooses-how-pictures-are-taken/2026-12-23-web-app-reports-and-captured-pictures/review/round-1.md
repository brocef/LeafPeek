---
verdict: rejected
judges: 1
---

# Review, round 1

**Who reviewed:** a separate agent that only read, for the whole item against its criteria; Codex, which only read, for the last step; and the session that leads the work, which looked up the points under "What has to change" 1 to 3 in the texts. Steps 1 to 7 had two reviews each before they came into `main`. Just now: `tcw validate` without errors, the repository's tests 71 passed.

## Criteria

- **Met by the code and its tests:** 1 (with `--plain` on the page alone), 2 to 8, 10 to 12, 14, 16. 9: the tests are there; that each was seen to fail is the round's word.
- **Not checkable by reading:** 13 (the numbers are in the plan, the script holds both limits) and 17 (the runs on a Mac and on Windows).
- **15:** met by a test on each system; on Windows the site is ended by force there, and no window is closed.
- **18: not met.** See below.

## What has to change

1. `docs/recordings.md` does not say that only one program collects into a folder, and that a second one refuses until its plugin is started again. Near "Within one LeafPeek" it still says that nothing is promised between two programs.
2. `docs/recordings.md`, on answers meant for an earlier run of the plugin: only an answer with the request's number ends a wait now.
3. The capabilities `development-tasks` and `development-reports` end with "Without the variable … the plugin is not there", which is not so with `npm run dev`. `development-tasks` also leaves out that pictures are exact or the browser's, and that a browser makes no recordings.
4. `development.test.ts`: a held answer gets its number only after the site has answered, so two could change places. The number belongs before it.
5. `tests/browser/measure/`: a step that is still open when the numbers are asked for can fall to the wrong side, and a slow step that is no request is only printed. Close the step first, and hold the longest step of the time with reports against the limit.

**Smaller, to be done with them:** the test checks that `secret` looks like one, that the report shown is the one on the disk and the only one, and looks into stored `Blob`s too; `results.test.ts` gives a task folder of its own; `recordings.md` names `pictures` in a report's line, and that the count of left-over folders is fresh after each answer; `privacy.md` names the setting `data_folder`; with `--plain` the overlay's view is looked at as well; the implement round says by how much kept data may grow in the test of criterion 14.
