# Round 1: a plugin from a file that does not answer is off at once

Branch and worktree `plugin-that-does-not-stop`, code at 56bef712d.

## What was done

1. **A sleep counts for nothing** (3bfb14fd7): tests alone, for what was so already, and for what the table of ends says and no test held.
2. **The rule and the words** (7917e5770): a hang of a plugin from a file turns it off at its first time. The words on what may go on stand behind a hang, behind "not opened in time" and behind the third end of one from a file. After each of them a start by the player waits for the 45 seconds.
3. **Documents and records** (278e5923e): as the plan lists them.
4. **The trial in a slowed browser** (53485f206): its numbers are in the comment of 1 January 2027, 08:13 UTC.
5. **After the code review** (56bef712d): the question before loading a file says that a plugin can slow the computer down until LeafPeek's tabs are closed. The notice says "LeafPeek's own has its place again, and stays off." when the player had turned that one off.

## Tests, all at 56bef712d, 1 January 2027

| | Mac | Windows |
|---|---|---|
| `cargo dev test` | 1,984 passed, 0 failed, 28 left out | 1,953 passed, 0 failed, 26 left out |
| `npm test` at the root | 1,817 + 42 + 274 + 13 and 122 passed | 1,817 + 42 + 274 + 13 and 118 passed |
| `npm test` of the web app | 1,195 passed | 1,184 passed |
| `npm run test:browser` | 200 passed, 2 left out | 181 passed, 21 left out |

## What the plan or the spec got wrong

- The plan had said that no built file changes. The record of the built app counts the library's tests among its inputs, so it does. The plan was put right.
- Chromium's own brake does not reach a plugin's worker. The trial stopped and let go the plugins' process by signals in its place.
- The spec had not seen that the notice said "LeafPeek's own runs again" also when the player had turned that one off. It was so before this item, and is mended here.

## Records changed

`plugins/load-from-file` and `host/isolation`, as `capabilities.yaml` declares. No term of the taxonomy.
