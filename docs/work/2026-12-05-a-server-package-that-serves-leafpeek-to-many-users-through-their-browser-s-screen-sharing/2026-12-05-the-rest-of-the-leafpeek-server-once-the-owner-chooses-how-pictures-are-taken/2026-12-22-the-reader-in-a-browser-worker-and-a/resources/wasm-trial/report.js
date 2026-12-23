// The short report that the player can copy: numbers about speed, and nothing that was read from the game.
const at = (list, part) => {
  const sorted = [...list].sort((a, b) => a - b);
  return sorted.length ? Math.round(sorted[Math.min(sorted.length - 1, Math.floor(part * sorted.length))]) : null;
};
const three = (list) => ({ median: at(list, 0.5), p95: at(list, 0.95), most: at(list, 1) });
const MOST_SLOW = 40;
/** A picture that took over a second, or that came over a second and a half after the one before was done, is told one by one with what the worker did around it. */
const slow = (row, n, rows) => row.whole > 1000 || (n > 0 && row.gap !== null && row.gap - rows[n - 1].whole > 1500);

function about(rows) {
  const gaps = rows.map((row) => row.gap).filter((gap) => gap !== null);
  return { pictures: rows.length, "a second": gaps.length ? +(gaps.length / (gaps.reduce((a, b) => a + b, 0) / 1000)).toFixed(2) : null, "gap ms": three(gaps), "gaps over 1 s": gaps.filter((gap) => gap > 1000).length,
    "reading ms": three(rows.map((row) => row.read)), "everything ms": three(rows.map((row) => row.whole)), "yardstick ms": +(rows.reduce((sum, row) => sum + row.after, 0) / rows.length).toFixed(2) };
}

export function report(rows) {
  if (rows.length === 0) return { pictures: 0 };
  const groups = { "in front": rows.filter((row) => !row.hidden), hidden: rows.filter((row) => row.hidden) };
  const slowOnes = rows.filter(slow);
  return {
    minutes: +((rows.at(-1).at - rows[0].at) / 60_000).toFixed(1),
    ...Object.fromEntries(Object.entries(groups).filter(([, some]) => some.length).map(([name, some]) => [name, about(some)])),
    "python memory MB": { first: Math.round(rows[0].heap / 1e6), last: Math.round(rows.at(-1).heap / 1e6) },
    "saves ms": three(rows.map((row) => row.saving).filter((ms) => ms > 0)),
    sizes: [...new Set(rows.map((row) => `${row.size}, ${row.bar} rows cut`))],
    "slow ones": slowOnes.length,
    "the last slow ones": slowOnes.slice(-MOST_SLOW).map((row) => ({ second: Math.round((row.at - rows[0].at) / 1000), hidden: row.hidden, "gap ms": row.gap && Math.round(row.gap), "everything ms": Math.round(row.whole),
      "fetching ms": Math.round(row.fetch), "reading ms": Math.round(row.read), "plugins ms": Math.round(row.plugins), "clean-up ms": Math.round(row.gc), "memory grew MB": Math.round(row.grew / 1e6), "saving before ms": Math.round(row.saving),
      "yardstick before and after ms": [+row.before.toFixed(2), +row.after.toFixed(2)], at: row.clock })),
  };
}
