# Milestone 3: apps and the host

Build the app protocol and Python app kit, the recent-events buffer with resuming and run identifiers, the host with its app and extension manager (separate Python environments, start and stop while running), worker processes for extensions with time limits and safe defaults; turn the EXP tracker into an app and add a map-visit log app that uses no EXP; add the map name, mesos and party size readers.

Done when the isolation and protocol tests of section 14.4 pass, both apps install, start and stop while the host runs, frame tests pass for the new readers, and sequence tests cover map changes.

## Origin

Milestone plan in docs/design.md section 17, turned into work items at the project owner's request (2026-12-01).

## References

- docs/design.md — the design this milestone delivers; section 17 states its "done when".

Blocked by leafpeek.work/2026-12-01-milestone-2-state-events-helpers-embedding-and-the-exp-example: apps and the host deliver the events and helpers built there.