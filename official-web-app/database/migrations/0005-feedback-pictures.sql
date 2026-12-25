-- The picture of the game that a player can add to a problem: at most one for each, which goes with its report and so with the account (docs/design.md, "Feedback").
--
-- No check on what is in it: Postgres writes a row that a check refuses into its log. shared/png.ts has looked at it before.
create table feedback_pictures (
  feedback uuid primary key constraint feedback_pictures_feedback_fkey references feedback (id) on delete cascade,
  png bytea not null,
  bytes integer not null, -- of the PNG, so that adding them up reads no picture
  width integer not null,
  height integer not null,
  created_at timestamptz not null default now()
);
-- A report has one picture. This stays true when that is deleted.
alter table feedback add column had_picture boolean not null default false;
-- A PNG is packed already, so Postgres does not try to pack it once more.
alter table feedback_pictures alter column png set storage external;
alter table feedback_pictures enable row level security;
