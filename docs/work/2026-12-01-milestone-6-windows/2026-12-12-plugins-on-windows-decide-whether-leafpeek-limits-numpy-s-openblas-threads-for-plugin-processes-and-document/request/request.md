# Plugins on Windows: OpenBLAS threads

## What and why

On Windows, NumPy's OpenBLAS reserves memory for each logical processor when it starts. Measured on the Windows PC (16 logical
processors), 2026-12-13: a Python that imports NumPy and multiplies two small matrices commits 532 MB without
`OPENBLAS_NUM_THREADS`, and 50 MB with it set to 1 (19 threads against 4). `leafpeek run` and `leafpeek record` set it to 1 for
LeafPeek's own process unless the player already set it (Windows part 3; leafpeek/cli.py:44-53). Whether plugin processes
get the same limit was left as a separate decision: it changes what third-party plugins, which may do heavy analysis, get on
Windows; on the Mac NumPy uses Accelerate and nothing changes. Decide, and say so in docs/plugins.md.

## Product changes

Plugin authors learn from docs/plugins.md how many threads NumPy's OpenBLAS gets in a plugin's process, and how to get more
if their plugin needs them. Players get whatever memory use the decision leads to on the game's computer. *Assumption (no
requester to ask): what plugins get today (see below) may change if the decision says so.*

## Out of scope

Other libraries' thread pools (OpenMP, MKL, numexpr); the core's own limit, which is decided (Windows part 3); the Mac, where
NumPy uses Accelerate.

## Constraints

- Found while writing this request (2026-12-13): plugin processes already inherit the limit, without anyone deciding it. The
  host starts each plugin with a copy of its own environment (`leafpeek/host/plugins.py:247`, `env={**os.environ, ...}`), and
  `leafpeek run` has set `OPENBLAS_NUM_THREADS=1` in that environment before any plugin starts. So today the decision is
  between keeping that on purpose (and saying so) and changing it.
- LeafPeek runs beside the game on the same computer: memory it takes is memory the game doesn't get.

## References

- Plan review 1 of Windows part 2 (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows),
  2026-12-12, which moved it here; the 492 of 595 MB measured in `leafpeek record` there.
- leafpeek/cli.py `limit_threads`, design.md section 12 ("For `leafpeek run` and `leafpeek record`, NumPy's OpenBLAS starts one
  thread..."), docs/plugins.md.
