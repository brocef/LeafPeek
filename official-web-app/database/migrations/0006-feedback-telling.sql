-- When whoever runs the app was last told that something new was reported (docs/design.md, "Feedback"). One row, with two times and nothing of a player.
create table feedback_telling (
  only_row boolean primary key default true check (only_row),
  tried_at timestamptz, -- when the last message was begun
  up_to timestamptz not null default '-infinity' -- all that came until then was told
);
insert into feedback_telling default values;
alter table feedback_telling enable row level security;
