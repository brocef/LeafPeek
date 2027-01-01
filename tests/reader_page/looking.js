// A page without a shared game: LeafPeek looks at what is kept and breaks, for tests/browser/after-a-fault.test.mjs. What the page sees before the fault and after it.
import { BrowserReader } from "/lib/reader/index.js";
import { breaks, faults, PART, plugin, until } from "/reader-that-breaks.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

try {
  const reader = new BrowserReader("/reader/1-0/breaking-worker.js", { keep: PART, looking: true }), refused = [];
  const shows = (view) => plugin(view, "market_analyzer")?.web_panel?.length > 0;
  const seen = async () => {
    const { view, state } = reader.connection.current(), { stage, restarted } = reader.current();
    refused.push(await reader.connection.send({ type: "turn", plugin: "progression_tracker", on: true }));
    return { stage, restarted, state, notices: view.notices, plugins: view.plugins.map(({ name, on, started, without_game }) => [name, on, started, without_game === true]) };
  };
  await until(reader, (_, view) => shows(view));
  const before = await seen();
  await breaks({ inside: "page_call", at: 1, times: 1 });
  await until(reader, ({ restarted }, view) => restarted && faults(reader) === 1 && shows(view));
  const after = await seen();
  void step("finishes the reader");
  await tell("/told", { before, after, refused, finished: [await reader.finish(), reader.current().stage] });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
