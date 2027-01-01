// The page of report.mjs: reads the made-up game for a while, and then again with one report after another.
import { BrowserReader } from "/lib/reader/index.js";
import { sharedPicture } from "/shared-picture.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const channel = new BroadcastChannel("report");
/** What the worker did since this was last asked. */
const done = () => new Promise((settle) => {
  channel.onmessage = ({ data }) => settle(data);
  channel.postMessage(null);
});

try {
  const { address, pace, seconds, reports } = await (await fetch("/what.json")).json(), reader = new BrowserReader(address, {});
  const texts = () => (reader.connection.current().view?.plugins?.find(({ name }) => name === "development")?.panel ?? []).flatMap(({ pieces }) => pieces.map(({ text, button }) => text ?? `[${button}]`));
  /** The first text or button of the panel for which this is true, once there is one. */
  const shows = (is) => new Promise((settle, fail) => {
    const stop = [], look = () => {
      const { stage, why } = reader.current(), found = texts().find(is);
      if (found === undefined && stage !== "failed" && stage !== "ended") return;
      stop.forEach((its) => its());
      if (found === undefined) fail(new Error(`the reader ${stage}: ${why}`));
      else settle(found);
    };
    stop.push(reader.subscribe(look), reader.connection.subscribe(look));
    look();
  });
  const press = async (id) => {
    await shows((text) => text === `[${id}]`);
    const { taken, reason } = await reader.connection.send({ type: "click", plugin: "development", id });
    if (!taken) throw new Error(`${id}: ${reason}`);
  };
  void reader.read(await sharedPicture("/picture.png"));
  await shows((text) => text === "[Report]");
  await reader.connection.send({ type: "setting", owner: "core", name: "pictures_per_second", value: pace });
  /** What was done while this ran, and for how long. */
  const during = async (does) => {
    await done();
    const from = performance.now();
    await does();
    return { lasted: performance.now() - from, ...(await done()) };
  };
  const without = await during(() => new Promise((settle) => setTimeout(settle, seconds * 1000))); // the time itself is what is measured
  let last = "";
  const withThem = await during(async () => {
    for (let n = 0; n < reports; n += 1) {
      await press("Report");
      await press("Hover not counted");
      last = await shows((text) => /^(saved report-|Nothing was saved|No answer|.*failed)/.test(text) && text !== last);
      if (!last.startsWith("saved ")) throw new Error(last);
    }
  });
  await tell("/told", { without, withThem });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
