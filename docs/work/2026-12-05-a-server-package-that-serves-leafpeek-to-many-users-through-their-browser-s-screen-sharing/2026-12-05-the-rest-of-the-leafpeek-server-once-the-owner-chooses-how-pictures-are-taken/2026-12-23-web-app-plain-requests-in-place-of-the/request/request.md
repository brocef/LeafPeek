# Web app: plain requests in place of the WebSocket, asked only when there is a reason

The page's standing connection (a WebSocket) and the program that holds it (`official-web-app/session/`) go. The page learns by plain requests whether it is
still signed in and which version the site has. The server is then one program and a database, which is cheaper to run and can also run where no standing connection is possible.

- **The news rides along** with each answer to the page's own requests. Settings and history, which will make such requests, come with later items.
- **The page asks** when it opens, when the player comes back to its tab, and otherwise every 5 minutes.
- **Renewing the sign-in** stays apart: at each opening, as today, and then once a day.
- **Tabs of one browser** tell each other of a sign-out at once.

It takes packages out (`ws`, `@types/ws`), so the owner reviews it before it is merged.

## Origin

Child 30 of the revised plan on branch `architecture-spec`, and the owner's decision of 2026-12-23 (this item's parent, comments).

## References

- The parent's `spec/spec.md`, section 5, and `plan/plan.md`, "Child 30", on branch `architecture-spec`: what goes and what comes.
