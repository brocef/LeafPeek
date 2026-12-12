# Plugins on Windows: OpenBLAS threads

On Windows, NumPy's OpenBLAS reserves about 31 MB of memory for each logical processor (492 of 595 MB in `leafpeek record` on a
16-thread PC, barely touched; measured by the Windows session, 2026-12-12). Part 3 sets OPENBLAS_NUM_THREADS for LeafPeek's own
process. Whether to set it for plugin processes too is a separate decision: it changes what third-party plugins, which may do
heavy analysis, get on Windows; on the Mac NumPy uses Accelerate and nothing changes. Decide, and say so in docs/plugins.md.

## Origin

Plan review 1 of Windows part 2 (leafpeek.work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows),
2026-12-12, moved it out of that part.
