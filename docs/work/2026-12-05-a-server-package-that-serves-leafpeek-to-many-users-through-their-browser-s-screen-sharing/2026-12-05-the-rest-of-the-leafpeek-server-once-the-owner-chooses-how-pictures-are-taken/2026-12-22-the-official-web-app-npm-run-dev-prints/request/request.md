Seen at the owner's first real sign-in, 2026-12-22. In development Next.js prints a line for every request, with the whole address. For `/api/auth/callback/discord` that holds Discord's `code` and our `state`.

**How bad:** little. The code is spent by the time the line is read, and only `npm run dev` prints it. But the app's rule is that no log holds a code, and somebody may paste such an output into a report.

**Wanted:** the line for the callback is left out, or stands there without what follows the `?` (Next.js has a setting for the requests it prints, `logging.incomingRequests`; check it in the installed version). A test with `npm run dev` holds it. See also that the production start prints none, which the tests of the logs seem to cover.
