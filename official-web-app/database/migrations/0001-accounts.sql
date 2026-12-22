-- The players' accounts, how they sign in, and which of these files a database holds (the spec's section 8).
-- A file is never edited once merged: a change is a new file. No file ends or begins a transaction, since migrate.ts applies
-- all that are new in one.
--
-- The sign-in library writes these tables. A column it knows and that must stay empty has a check, so that a later version of
-- the library that fills it makes sign-in fail rather than store it.

create table migrations (
  number integer primary key,
  applied_at timestamptz not null default now()
);

create table accounts (
  id uuid primary key default gen_random_uuid(),
  name text not null, -- the player's name at Discord
  picture text, -- the address of their picture at Discord
  email text not null unique check (email like '%@discord.invalid'), -- made up from the Discord id: the library needs a value
  email_verified boolean not null default false,
  deleting_since timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table discord_identities (
  id uuid primary key default gen_random_uuid(),
  account_id uuid not null references accounts (id) on delete cascade,
  provider text not null,
  discord_id text not null unique,
  access_token text check (access_token is null),
  refresh_token text check (refresh_token is null),
  id_token text check (id_token is null),
  access_token_expires_at timestamptz check (access_token_expires_at is null),
  refresh_token_expires_at timestamptz check (refresh_token_expires_at is null),
  scope text check (scope is null),
  password text check (password is null),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index on discord_identities (account_id);

create table sign_in_sessions (
  id uuid primary key default gen_random_uuid(),
  account_id uuid not null references accounts (id) on delete cascade,
  token text not null unique,
  expires_at timestamptz not null,
  ip_address text check (ip_address is null),
  user_agent text check (user_agent is null),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create index on sign_in_sessions (account_id);

-- However often a session is renewed, it ends 90 days after it was made. When it was made cannot be changed later, nor be in
-- the future. Counted in hours: 90 days would be an hour more or less where the clocks changed in between.
create function session_ends_after_90_days() returns trigger language plpgsql as $$
begin
  if tg_op = 'UPDATE' then
    new.created_at := old.created_at;
  else
    new.created_at := least(new.created_at, now());
  end if;
  new.expires_at := least(new.expires_at, new.created_at + interval '2160 hours');
  return new;
end
$$;
create trigger session_ends_after_90_days before insert or update on sign_in_sessions
  for each row execute function session_ends_after_90_days();

create table sign_in_attempts (
  id uuid primary key default gen_random_uuid(),
  identifier text not null unique,
  value text not null,
  expires_at timestamptz not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
