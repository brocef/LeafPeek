# Milestone 5: prove the interfaces and freeze them

Write an extension in its own package outside this repository that adds a reader (for example buff icons), and a second analyzer (for example a general text-recognition library) compared with the built-in one using `leafpeek compare`. Then review the public interfaces against the five uses in section 1.3 and freeze them as 1.0 if they served well.

Done when the outside extension passes its own tests using only the public test kit, the comparison report and the interface review are written down.

## Origin

Milestone plan in docs/design.md section 17, turned into work items at the project owner's request (2026-12-01).

## References

- docs/design.md — the design this milestone delivers; section 17 states its "done when".

Blocked by leafpeek.work/2026-12-01-milestone-4-frames-from-elsewhere: the freeze needs all five uses of section 1.3, including the remote engine.