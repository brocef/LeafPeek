# Implement, round 2

Answers one accepted review finding, on `test_the_ending_is_ignored_in_every_folder` in `tests/test_untracked_pictures.py`.

- **Finding (a): the test also read rules outside the repository.** `git check-ignore` reads the contributor's global excludes
  file and `.git/info/exclude` too, so a global `*.png` rule failed the ordinary-picture case and a global `*.untracked.png`
  rule hid a missing repository rule. **Fix:** the test runs `git -c core.excludesFile=<os.devnull> check-ignore -v -n
  --no-index`, which switches the global file off and prints the file and pattern that decided each path. An ignored sample
  must be decided by `.gitignore` with the pattern `*.untracked.png`; for the ordinary picture, the deciding rule (if any)
  must not come from `.gitignore`. A rule in `.git/info/exclude` is named as such in that output, so it can neither pass
  nor fail the test.
- **Finding (b): it asserted the sample paths do not exist,** though such files may lawfully exist on a contributor's
  computer. **Fix:** the samples sit under a folder name no real folder has (a fixed UUID) and the existence check is gone.
  `--no-index` keeps a tracked file from changing the answer.

The test still skips where `git` is missing or the folder is not the top of a working tree.
