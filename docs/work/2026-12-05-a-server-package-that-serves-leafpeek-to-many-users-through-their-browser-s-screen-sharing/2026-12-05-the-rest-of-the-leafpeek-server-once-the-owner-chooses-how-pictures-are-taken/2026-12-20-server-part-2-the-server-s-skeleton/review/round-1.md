---
verdict: accepted
judges: 7
---

# Review round 1

It judges the whole of part 2, now the official LeafPeek web app in `official-web-app/`, at eeafde08.

- **Round A** (sign-in, sessions, accounts) was reviewed independently: to be merged with notes. Its two findings were repaired.
- **Round B** (the container and updates) was reviewed independently: six findings, all repaired in implement round 7, and one suspicion of the reviewer proved true and was repaired too, a restore that dies midway.
- **The Windows session** ran the README's blocks in Git Bash with stand-ins for docker and git. Its three points are repaired and were tried again.
- **The orchestrator** read the changes, the README and the test that keeps the app apart from the library, and compared the versions with those the owner approved.

**Tests at eeafde08**
- **Mac:** full Python run 10336 passed, 154 skipped, timing 135; `npm test` 539 and 6; the app's plain tests 74, database 280, browser 10. Its container tests, 37, ran at d5e35142, before the chart's names and main were merged in.
- **Windows:** full Python run 9994 passed, 480 skipped, timing 133; `npm test` 539 and 6. The app's own tests did not run there at this commit, since that computer's Node is too old for it.

**Not tried by anyone:** real Discord, Linux, a real domain and certificate.
