The owner decided on 2026-12-15: some tasks need pictures that show players' names (nameplates, chat). Such a picture may be kept inside the repository's folders only if its file name ends in `.untracked.png`, and every file ending that way is ignored by Git, so it never reaches the public repository.

What this needs:
1. `.gitignore` ignores `*.untracked.png` everywhere in the repository.
2. A test fails if any file Git tracks ends in `.untracked.png` (a `git add -f` would get past `.gitignore`), and skips with a reason where git or the repository's history is not available.
3. Any test that uses such a picture skips, with a reason naming the file, when the picture is absent, since other machines and fresh clones will not have it.
4. The rules are written down where agents and developers read them: design section 14.5, docs/recordings.md ("What may enter the repository"), CLAUDE.md and AGENTS.md ("Working here"). Whole frames still stay in the data folder as before; the new ending is for pictures that must sit inside the repository's folders and show names.

A check made the same day found no picture already tracked that needs cleaning: no whole frames in the current tree or in Git's history; the status-bar crops have the name line blank; the shop crops show item rows and the character's look, not names.
