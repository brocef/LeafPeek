# Milestone 2: state, events, helpers, embedding and the EXP example

Build value acceptance, groups, gaps, sessions, identity check, events and subscriptions (section 7), the helpers (level-ups, EXP progress, deaths, rates), the embedding interface including several engines in one process, and the EXP tracker example, embedded, with a Tk overlay.

Done when the state tests and every sequence test of section 14.3 pass, two engines in one process give the same events as each alone, and one recorded, labelled hour of play passes the rare-event checks with correct final values and totals.

## Origin

Milestone plan in docs/design.md section 17, turned into work items at the project owner's request (2026-12-01).

## References

- docs/design.md — the design this milestone delivers; section 17 states its "done when".

Blocked by leafpeek.work/2026-12-01-milestone-1-extension-and-analyzer-interfaces-and-the-status-bar: the state layer consumes the readings the status bar readers produce.