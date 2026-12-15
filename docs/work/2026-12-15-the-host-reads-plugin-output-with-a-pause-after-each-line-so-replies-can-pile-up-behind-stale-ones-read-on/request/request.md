# The host reads plugin output with a pause after each line

`leafpeek/host/plugins.py`, `_read` (around line 288), sleeps `max(0.02, 4 x processing time)` after every line a plugin
writes. When a plugin writes faster than that (one reply per host step, under load), lines pile up in the pipe (up to 64 KB,
several hundred small replies) and a new reply waits behind the stale ones. A test that sent 77 drawings from a running plugin
twice waited over 10 s for one reply inside the full suite (UI parts item, implement round 2); the combined review traced this
as the likely cause, not proven. In production the host steps every 0.1 s, so the margin is about five times, until a drawing
takes over about 25 ms to check (near 1 MB on a loaded machine).

Asked:
- Read lines as they arrive, with no fixed pause (the owner's rule: wait on events and messages, never a fixed sleep). If the
  pause exists to limit CPU spent checking, keep only the newest drawing and drop stale ones, or limit by work done, and
  say so.
- Restore a test that sends every refused case from a running plugin (the test plugin replies only when its mode changes),
  and a test that a burst of stale replies does not delay the newest.

Origin: the combined review of UI parts and the overlay canvases, 2026-12-15.
