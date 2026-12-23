-- What Supabase's sign-in program needs before its first start: a user and a schema of its own. It makes its tables by itself. At Supabase all this is there.
-- Postgres's image runs this file once, when it makes a new volume (/docker-entrypoint-initdb.d/), as the database's owner.

\getenv password POSTGRES_PASSWORD
create role supabase_auth_admin noinherit createrole login password :'password';
create schema auth authorization supabase_auth_admin;
grant create on database :"DBNAME" to supabase_auth_admin;
alter role supabase_auth_admin set search_path = auth;
