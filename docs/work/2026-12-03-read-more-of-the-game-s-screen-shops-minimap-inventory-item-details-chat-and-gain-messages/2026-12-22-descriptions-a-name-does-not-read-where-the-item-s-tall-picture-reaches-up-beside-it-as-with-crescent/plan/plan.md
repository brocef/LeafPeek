# Plan

1. **The real crop.** `tests/fixtures/glowing-name/dark-seraphim.png` and `crops.json`: the name and the picture's panel. Look at it for players' names before it is committed.
2. **Failing tests.** `tests/test_glowing_name.py`, for criteria 1 to 5. Done when they fail on the code as it is.
3. **The second look.** `leafpeek/builtin/descriptions.py`: `_name` asks `_name_in` in exact colours, then in near ones (`_without_glow`); `DescriptionReader.read` hands it the browser's own pixels. Done when step 2's tests and the near tests of descriptions pass.
4. **Every stored picture before and after** (criterion 6), with both sets of letters, each newly read name looked at by eye. A script outside the repository does it.
5. **Drawn names of the whole tables** under random glows, to look for a name read as another. Also outside the repository.
6. **Time** for a picture before and after.
7. **The full suite**, `check-rules` and `tcw validate`.

## Documentation Sync

- `docs/design.md` [Design-Decision]: the second look, in the list of readers.
- `docs/release-notes/upcoming/2026-12-22-descriptions-a-name-does-not-read-where-the-item-s-tall-picture-reaches-up-beside-it-as-with-crescent.md` [User-Visible].
- `docs/capabilities/reading/item-descriptions`: the new reading and its limit.
- `docs/compatibility.md`: no change; no system, size or limit in its tables changes.

## Verification

Tests cannot show a real glowing item from Windows or a browser. QA does, where the owner has one.
