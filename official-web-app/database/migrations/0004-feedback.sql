-- What players report and suggest, and the table through which every table of players points to Supabase's own (docs/design.md, "The database").
--
-- At Supabase the app's user may point to nothing in the schema "auth". So there the operator makes "players" in the SQL Editor (`npm run site -- players`), and this file only looks whether
-- it is ours: without its pointer, or without the cascade, deleting an account would leave what the player wrote. LP001 and LP002 are errors of our own, which migrate.ts explains.

do $$
declare
  ours oid := (select c.oid from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'public' and c.relname = 'players');
  theirs oid := (select c.oid from pg_class c join pg_namespace n on n.oid = c.relnamespace where n.nspname = 'auth' and c.relname = 'users');
begin
  if ours is null then
    begin
      create table public.players (id uuid primary key);
      alter table public.players enable row level security;
      if theirs is not null then
        alter table public.players add constraint players_id_fkey foreign key (id) references auth.users (id) on delete cascade;
      end if;
    exception when insufficient_privilege then
      raise exception using errcode = 'LP001', message = 'it is missing';
    end;
    return;
  end if;
  if theirs is null then
    return;
  end if;
  if not exists (select from pg_constraint c join pg_attribute a on a.attrelid = c.conrelid and a.attnum = any (c.conkey)
      where c.conrelid = ours and c.contype = 'p' and cardinality(c.conkey) = 1 and a.attname = 'id' and a.atttypid = 'uuid'::regtype) then
    raise exception using errcode = 'LP002', message = 'its key is not the column id';
  end if;
  if not exists (select from pg_constraint c join pg_attribute a on a.attrelid = c.conrelid and a.attnum = any (c.conkey) join pg_attribute b on b.attrelid = c.confrelid and b.attnum = any (c.confkey)
      where c.conrelid = ours and c.contype = 'f' and c.conname = 'players_id_fkey' and c.confrelid = theirs and c.confdeltype = 'c' and c.convalidated and cardinality(c.conkey) = 1
      and a.attname = 'id' and b.attname = 'id') then
    raise exception using errcode = 'LP002', message = 'it does not point to the accounts so that it goes with them';
  end if;
  if not (has_table_privilege(ours, 'SELECT') and has_table_privilege(ours, 'INSERT') and has_table_privilege(ours, 'REFERENCES')) then
    raise exception using errcode = 'LP001', message = 'the app may not use it';
  end if;
  if not (select relrowsecurity from pg_class where oid = ours) then
    raise exception using errcode = 'LP001', message = 'it has no row level security';
  end if;
  if row_security_active(ours) and not exists (select from pg_policy where polrelid = ours and polcmd = '*' and polpermissive
      and (select oid from pg_roles where rolname = current_user) = any (polroles)) then
    raise exception using errcode = 'LP001', message = 'the app does not get through its row level security';
  end if;
end
$$;

-- No check on what a player wrote: Postgres writes a row that a check refuses into its log.
create table feedback (
  id uuid primary key, -- made by the page, so that a second try is the same
  account uuid not null constraint feedback_account_fkey references players (id) on delete cascade,
  kind text not null check (kind in ('problem', 'idea')),
  words text not null,
  details jsonb not null,
  state text not null default 'new' check (state in ('new', 'planned', 'done', 'declined')),
  state_since timestamptz not null default now(),
  led_to text, -- the work item or issue that came of it
  created_at timestamptz not null default now()
);
create index on feedback (account, created_at);
create index on feedback (created_at);
alter table feedback enable row level security;
