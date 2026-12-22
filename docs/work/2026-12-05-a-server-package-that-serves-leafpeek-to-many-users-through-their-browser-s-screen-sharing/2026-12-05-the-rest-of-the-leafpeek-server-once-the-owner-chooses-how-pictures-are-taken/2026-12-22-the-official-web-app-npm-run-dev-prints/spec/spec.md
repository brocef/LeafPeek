# Spec

`next.config.mjs` tells Next.js to leave out the line of every request under `/api/auth/callback/` (`logging.incomingRequests.ignore`). All other requests are still printed. This setting only concerns `next dev`; the production start prints no requests.

1. After a sign-in with Discord under `npm run dev`, the output holds no code, state, token, or player's id or name.
2. Other requests are still printed.
