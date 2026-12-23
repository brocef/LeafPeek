# Web app: Supabase signs players in, in place of Better Auth

Players sign in with Discord through Supabase Auth, and the library Better Auth with the tables it needs is taken out. The owner wants less to manage: the official site already uses
Supabase for its database.

- **Kept for players:** signing in with Discord, "Sign out" and "Sign out everywhere", and the profile page.
- **Kept for developers:** the full system runs on one computer, without an account anywhere, and signing in there with just a name.
- **Simple first:** Supabase's own way is taken where it does what is needed, and nothing is built around it without a reason.

Packages go and come, so the owner reviews it before it is merged. It comes before the site opens, while there are no accounts to move.

## Origin

The owner's decision of 2026-12-23, in the comments of this item's parent.

## References

- `official-web-app/shared/sign-in.ts` — the only file that names Better Auth.
- `official-web-app/database/migrations/0001-accounts.sql` — the tables that it needs.

Blocked by the item "plain requests in place of the WebSocket": it changes the same files, and is being built now.
