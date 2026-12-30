// The views for step 4a's run by hand with the released 0.4.0, out of those that 0.4.0 itself gave. Play them with ../step-3c/joined.mjs.
//
//   node views.mjs <tests/from_0_4_0/views.jsonl.gz> <folder to write to>
//
// It writes, for each of the two scales: `old`, as 0.4.0 gave them; `new`, as today's host gives them; `stand`, in which the Market Analyzer is from a file, as a stand-in for LeafPeek's own;
// and `without`, as 0.4.0 would give them if there were no Market Analyzer.
//
// 30 December 2026, on a Mac without the game, 5 views at scale 2 and 104 at scale 1, each pair played twice at scale 1:
// - `new` from the new page to the overlay of 0.4.0, and `old` from the page of 0.4.0 to the new overlay: the same words as 0.4.0 with itself, in all.
// - `stand` from the new page to the overlay of 0.4.0: the same words as with `without`.
// - `stand` with the new page and the new overlay: the same words as 0.4.0 with itself, but for "file ·" before the Market Analyzer.
// - In one view of the last two a line was folded in one run and not in the other. The same pair differs there from itself, too, and with the other run nothing differed.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";

const [from, to] = process.argv.slice(2);
const STAND = "market_analyzer";
const all = gunzipSync(readFileSync(from)).toString("utf8").trim().split("\n").map((line) => JSON.parse(line).view);
const kinds = {
  old: (view) => view,
  new: (view) => ({ ...view, elements: 1, plugins: view.plugins.map((plugin) => ({ ...plugin, from: "leafpeek" })) }),
  stand: (view) => ({ ...view, elements: 1, plugins: view.plugins.map((plugin) => ({ ...plugin, from: plugin.name === STAND ? "file" : "leafpeek" })) }),
  without: (view) => ({
    ...view, plugins: view.plugins.filter(({ name }) => name !== STAND),
    now: view.now?.map((panel) => (panel.unread ? { ...panel, unread: panel.unread.map((one) => (one.told_by ? { ...one, told_by: one.told_by.filter(({ plugin }) => plugin !== STAND) } : one)) } : panel)),
  }),
};
mkdirSync(to, { recursive: true });
for (const scale of [1, 2]) {
  const views = all.filter(({ picture }) => picture?.[0] === 1366 * scale);
  for (const [kind, change] of Object.entries(kinds)) writeFileSync(`${to}/${kind}-${scale}.jsonl`, views.map((view) => `${JSON.stringify({ view: change(view) })}\n`).join(""));
}
