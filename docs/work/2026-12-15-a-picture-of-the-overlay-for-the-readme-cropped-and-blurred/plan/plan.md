## Steps

1. **The game's scenes.** Create `tools/readme_game.py` with the recordings, frames, boxes and the invented market; change `tools/readme_pictures.py` to draw the real overlay on the covered frame. Proof: `tests/test_readme_pictures.py`, and the pictures themselves in a folder outside the repository.
2. **The price history.** Add `item-history` to `PICTURES`; create `docs/screenshots/item-history.png`. Proof: the same tests.
3. **The site.** Create `official-web-app/test/pictures/readme.test.ts` with its two made-up game pictures, and let `test/browser/canvas.ts` show another picture than its own; add the project in `vitest.config.ts` and the command in `package.json`; create `official-web-app/docs/pictures/sign-in.png` and `reading.png`. Proof: `npm run pictures`, `npm test`, `npm run typecheck`, and the browser tests that use the canvas.
4. **README.md.** Place the pictures without the game. Write the part with the game's pictures as a patch outside the repository, since those files may not be committed yet. Proof: `git apply --check`.
5. **Approval.** The owner looks at the five pictures of the game. After that, copy them to `docs/screenshots/`, apply the patch and commit both together.

## Documentation Sync

- `README.md` (Public-API): pictures, captions and the credit to Nexon (steps 4 and 5).
- `docs/screenshots/README.md` (Screenshots): the pictures, the rules for names, the sizes.
- `docs/design.md` (Design-Decision): the exception in section 14.5.
- `docs/recordings.md` (Recordings): the exception in "What may enter the repository".
- `official-web-app/docs/development.md`: the command.
- `AGENTS.md` (Agent-Rules) and the Screenshots entry in `.tcw/tcw-config.yaml`: one sentence each. They hold rules for agents, so they are changed only when the owner says so; until then a patch holds them.
- No release note: no player or plugin author notices a change in LeafPeek.

## Verification

No test can see a name that the listed boxes missed. Look at each finished picture in enlarged quarters, and let a reader who is not told what was covered list every name they can read or guess.
