# Implement, round 1

Branch `overlay-first-join`, worktree `.claude/worktrees/overlay-first-join`, commit 24898811. Nothing is merged or online.

## What was done

1. **What was pasted, and the connection.** `Overlay.connectWith` takes this site's own address with a code, puts the code into the page's memory and connects in the same press. All else is refused in the page.
2. **Field, button and sentences** are as in the tables of Design 3 and 5, one test for each row.
3. **The field** holds its text in the browser alone and has no name. It is emptied at the press, also after a refusal, and the keyboard is then at the field again.
4. **Signed out, to agree, sign-in away:** the new sentences, and no button.
5. **Documents:** the site's `docs/design.md`, the README's "Beside the official web app", the capability, a release note.

## Tests

| Command | Result |
|---|---|
| `npm test` | 1091 passed, types without an error |
| `npm run test:full` | 127, 622 and 161 passed (build, database, browser), none skipped |
| `pytest tests/test_official_web_app_apart.py` | 5 passed |
| `tcw validate` | 0 errors, 0 warnings |

- The plain tests were seen to fail first. The browser tests were written beside the code and passed at once, so the code was then broken on purpose: the code kept in `sessionStorage`, the field not emptied, the code sent to the
  server, and written into the page's HTML. The tests for criterion 11 failed each time.
- The look for the code covers the address, the history, cookies, `localStorage`, `sessionStorage`, IndexedDB, the console, every request to the site, and the server's output.
- Criterion 14: `git diff main` names no file under `leafpeek/` or `web/`.

## What the plan or spec got wrong

- **The spec's correction to the line was not enough.** The connection forgets that the key was refused as soon as the overlay is closed, which is what the page asks for. So `Overlay` remembers it (`refused`) until an overlay takes the key.
  In that time the page also leaves out "This browser and the overlay know each other", which would be untrue. A page that is loaded again has forgotten it, until it reads and is refused once more.
- **The README's step 3** changed too, since whoever pasted the address has no second press.

## Privacy

The Privacy Policy and `docs/privacy.md` were read against the change and stay true: the site gets neither the code nor the key, and nothing new is kept.

## Looked at

Pictures at 1200, 700 and 380 pixels; the site has one look, a dark one. At 380 the side bar takes more than a third of the window, and a refused key's or code's older warning makes the page 37 pixels too wide. The library's styles name 700 pixels as the
narrowest window the pages are meant for, so this was left.

## After the review

- **The sentence on an overlay that runs already** could make a player close the very overlay whose address they had come to paste. It now speaks only of one that printed no address.
- **Edge's help with writing** is off for the field too (`writingsuggestions`), since it can send away what is typed. Not tried in Edge.
- **Left as they are:** a browser with an old key, into which a used address is pasted, says that the two know each other until it reads the game; and an overlay that closes in the middle of the greeting makes the line show `--join` until the next connection. Neither keeps anybody from joining.
