Found in the bold12 code review, 2026-12-16 (report: review round 1 of the bold12 item).

When the data folder cannot be written, the engine's sample keepers (the bold14 name samples, and the bold12 value-line samples) start their writer thread again on every frame, and the failure is only logged once. Also, `description_font` given a source folder that does not exist, or a task's parent folder, gives nothing and no message.

Asked: stop trying (and say so once) after the first failure to write, without a thread started per frame; say plainly when a source folder is missing or holds nothing readable. A test for each.
