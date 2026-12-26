-- Which version of the terms a player agreed to, and which version of the Privacy Policy they ticked to have read, which is no consent. The numbers stand for exact words
-- (shared/agreement.ts). It goes with the account. All three stand in the key, so that a player can agree to a later version too. Today there is one row for each account at the most.
create table agreements (
  account uuid not null constraint agreements_account_fkey references players (id) on delete cascade,
  terms integer not null,
  privacy integer not null,
  agreed_at timestamptz not null default now(),
  primary key (account, terms, privacy)
);
alter table agreements enable row level security;
