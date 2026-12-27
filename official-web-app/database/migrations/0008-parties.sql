-- The parties of Party Quester (docs/design.md, "Parties"): who is in which one, what each member's page said last, and how often an account and all together have asked. What has ended counts as gone at
-- once and is deleted soon after (shared/party-store.ts). No text of a player has a check here: Postgres would write a row that it refuses into its log.
create table parties (
  id uuid primary key default gen_random_uuid(),
  code text not null constraint parties_code_key unique,
  made_at timestamptz not null default now(),
  open boolean not null default true -- whether the code still lets somebody in
);
alter table parties enable row level security;

-- The account is the key, so it is in one party at a time.
create table party_members (
  account uuid primary key constraint party_members_account_fkey references players (id) on delete cascade,
  party uuid not null constraint party_members_party_fkey references parties (id) on delete cascade,
  name text not null, -- as the player wrote it
  maker boolean not null,
  counts jsonb not null, -- by the item's id: how many, when they were read or typed, which of the two, and whether it can be more. An item without a number is not in it
  joined_at timestamptz not null default now(),
  asked_at timestamptz not null default now() -- when the account's page last asked
);
create index party_members_party on party_members (party);
alter table party_members enable row level security;

-- A party goes with its last member, however that one goes: by leaving, by joining another party, by being silent, or with the account. The lock lets two who go at the same moment see each other. At Supabase
-- the sign-in program deletes an account, and then this runs as that program's user, who may not touch our tables: hence "security definer".
create or replace function party_without_members() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  perform from public.parties where id = old.party for update;
  delete from public.parties where id = old.party and not exists (select from public.party_members where party = old.party);
  return null;
end $$;
revoke execute on function party_without_members() from public;
create trigger party_members_gone after delete on party_members for each row execute function party_without_members();
create trigger party_members_moved after update of party on party_members for each row when (old.party <> new.party) execute function party_without_members();

-- How many requests an account has made on a day (UTC), and all accounts together. The second holds nothing of a player.
create table party_requests_of_accounts (
  account uuid not null constraint party_requests_of_accounts_account_fkey references players (id) on delete cascade,
  day date not null,
  requests integer not null,
  primary key (account, day)
);
alter table party_requests_of_accounts enable row level security;
create table party_requests (
  day date primary key,
  requests integer not null
);
alter table party_requests enable row level security;
