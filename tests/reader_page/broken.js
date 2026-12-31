// LeafPeek's reader breaks while a page uses it, for tests/browser/after-a-fault.test.mjs: over a picture, over a click, and then over every picture.
import { BROKE_AT_ITS_END, heldElsewhere } from "/lib/reader/index.js";
import { openStore, wholeOf } from "/lib/reader/store.js";
import { begun, breaks, days, faults, goesOn, PART, set, until } from "/reader-that-breaks.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const SETTINGS = "settings/plugins/market_analyzer.yaml";

async function daysKept() {
  const store = await openStore(PART), text = new TextDecoder().decode(await wholeOf(store, SETTINGS, (await store.list()).files.get(SETTINGS)));
  store.close();
  return Number(/lookback_days: (\d+)/.exec(text)[1]);
}

try {
  const seen = {}, { reader } = await begun();
  await set(reader, 14);
  await until(reader, (_, view) => days(view) === 14);
  await breaks({ inside: "page_picture", at: 5, times: 1 });
  seen.picture = await goesOn(reader, 1);
  await breaks({ inside: "page_call", at: 5, times: 1 });
  seen.answer = await reader.connection.send({ type: "click", plugin: "progression_tracker", id: "Start session" });
  seen.click = await goesOn(reader, 2);
  void step("finishes the reader");
  seen.finished = [await reader.finish(), reader.current().stage, await daysKept()];
  seen.lines = reader.lines();

  const { reader: next, over } = await begun();
  seen.after = days(next.connection.current().view);
  await set(next, 21); // a moment before it breaks for good, so only the last save has it
  await breaks({ inside: "page_picture", at: 5, times: 100 });
  seen.over = await over;
  const failed = await until(next, (state) => state.stage === "failed" && state);
  seen.failed = { stage: failed.stage, why: failed.why, faults: next.lines().filter((line) => line.startsWith("Error: LeafPeek broke")).length, days: await daysKept() };

  const { reader: third } = await begun();
  await breaks({ inside: "page_files", at: 0, times: 1, how: "stack" }); // over the next save
  seen.save = await goesOn(third, 1);
  await breaks({ inside: "page_piece", at: 0, times: 1, how: "stack" });
  await set(third, 28);
  seen.saveOfAFile = await goesOn(third, 2);
  await breaks({ inside: "page_call", at: 1, times: 1, atItsEnd: true });
  void step("finishes the reader that breaks over it");
  const why = await third.finish();
  seen.atItsEnd = { told: why === BROKE_AT_ITS_END, stage: third.current().stage, held: await heldElsewhere(PART), days: await daysKept(), faults: faults(third) };
  seen.afterwards = [await third.finish(), third.current().stage];
  await tell("/told", seen);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
