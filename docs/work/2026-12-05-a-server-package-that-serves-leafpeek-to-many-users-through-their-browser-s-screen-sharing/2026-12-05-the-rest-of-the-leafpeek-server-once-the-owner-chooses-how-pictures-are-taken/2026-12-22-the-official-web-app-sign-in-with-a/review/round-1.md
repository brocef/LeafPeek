---
verdict: accepted
judges: 4
---

# Review round 1

- **An independent security review** at faa0d753: may merge. It found no way to have the sign-in on in a build, in Docker or on a server. Its three points are repaired in implement round 4: what the documents promise about proxies and forwarded ports, a leftover `.env` in Docker, and three rules without a test.
- **The orchestrator** read the safety code, the settings files and the last repairs.
- **The owner** decided on the settings files and on `.env.example` while this was built.
- **Accepted limit:** a plain forward of the port lets strangers in while the setting is on. The README says never to do it.

**The app's own tests at 67ed15aa, on the Mac:** plain 156, database 322, browser 11, container 48, all passed. They do not run on the Windows computer, whose Node is too old for the app. There the README's `cp -n` step was tried in Git Bash and works.

**Tests, joined with the other two changes of the day**
- **Mac, full run at 3bf702bf:** 10837 passed, 155 skipped; timing 141 passed, 2 skipped.
- **Windows, full run at 3bf702bf:** 10496 passed, 480 skipped; timing 139 passed, 5 skipped.
