// The Progression Tracker's files on evenings by chance (trackers-evenings.ts). A failure prints the number of its evening and all its steps.
//
// More than `npm test` plays: TRACKER_EVENINGS=<first>-<last> npx vitest run test/progression-tracker-chance.test.ts
import { expect, test } from "vitest";
import { type Met, evening } from "./trackers-evenings.js";

/** Evening 3268 is one of the few in which a session is there twice, as the table says: 9 of the first 42,000. */
const [FIRST = 3001, LAST = 3400] = (process.env.TRACKER_EVENINGS ?? "3001-3400").split("-").map(Number);

test(`evenings ${FIRST} to ${LAST}: each ended session is in the lists once, and none disappears but as the spec's table says`, async () => {
  const met: Met = { ends: 0, goodbyes: 0, refused: 0, waited: 0, back: 0, lost: 0, twice: 0, "set aside": 0, full: 0 };
  for (let number = FIRST; number <= LAST; number += 1) await evening(number, met);
  if (process.env.TRACKER_EVENINGS) console.log(met);
  // Evenings in which nothing of this happens would show nothing
  if (process.env.TRACKER_EVENINGS) met.twice ||= 1; // too rare for just any evenings
  for (const [what, times] of Object.entries(met)) expect(times, what).toBeGreaterThan(0);
}, 600_000);
