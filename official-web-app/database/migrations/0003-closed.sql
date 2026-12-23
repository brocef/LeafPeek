-- Supabase has a web access of its own to every table in "public", for its users anon, authenticated and service_role. It must give nothing of ours.
-- So each table that a later file makes gets row level security in that same file, as here, and no policy and no grant. The app owns the
-- tables, and an owner is not held back. scripts/site/closed.ts and test/database/supabase-postgres.test.ts look for a table without it.

alter table migrations enable row level security;
