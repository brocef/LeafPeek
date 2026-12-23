-- Supabase keeps the players' accounts and sign-ins from here on, in tables of its own (docs/design.md). Nobody had an account here yet: the site was not open.

drop table sign_in_attempts, sign_in_sessions, discord_identities, accounts;
drop function session_ends_after_90_days();
