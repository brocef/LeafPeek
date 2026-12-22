# Implement round 1

Built as the spec says. Without the setting the extended test fails on the state and the code; with it, it passes.

**The app's tests on the Mac:** plain 156, database 322, browser 11, all passed, and the type check. The database and browser groups were run at the same time, which made `name-sign-in.test.ts` fail to start: Next.js allows one `npm run dev` in a folder. Run alone, its 30 tests pass.
