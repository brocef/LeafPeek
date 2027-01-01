// The page of tests/browser/development.test.mjs: presses the buttons of the Development plugin and tells what its panel says. A canvas stands in for the game's window, so nothing of a screen is taken.
import { BrowserReader } from "/lib/reader/index.js";
import { sharedPicture } from "/shared-picture.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

try {
  const { address, steps } = await (await fetch("/what.json")).json();
  let worker;
  const reader = new BrowserReader(address, {}, (from) => (worker = new Worker(from, { type: "module" })));
  /** Every text and button of the panel. */
  const panel = () => {
    const its = reader.connection.current().view?.plugins?.find(({ name }) => name === "development");
    return (its?.panel ?? []).flatMap(({ pieces }) => pieces.map(({ text, button }) => text ?? `[${button}]`)).join("\n");
  };
  const shows = (words) => new Promise((settle, fail) => {
    const stop = [];
    const look = () => {
      const { stage, why } = reader.current(), done = stage === "failed" || stage === "ended" || panel().includes(words);
      if (!done) return;
      stop.forEach((its) => its());
      if (panel().includes(words)) settle(panel());
      else fail(new Error(`the reader ${stage}: ${why}`));
    };
    stop.push(reader.subscribe(look), reader.connection.subscribe(look));
    look();
  });
  const looks = async (count) => {
    for (let seen = 0; seen < count; seen += 1) await new Promise((settle) => { const before = reader.current().look, stop = reader.subscribe(() => reader.current().look !== before && (stop(), settle())); });
  };
  void reader.read(await sharedPicture("/picture.png"));
  const told = [];
  for (const { press, until, after, forged } of steps) {
    step(press ?? until ?? "looks");
    if (press) {
      await shows(`[${press}]`);
      const { taken, reason } = await reader.connection.send({ type: "click", plugin: "development", id: press });
      if (!taken) throw new Error(`${press}: ${reason}`);
    }
    if (forged) forged.forEach((message) => worker.postMessage(message));
    if (after) {
      await looks(after);
      await tell("/looked", panel());
    }
    if (until) told.push(await shows(until));
  }
  await tell("/told", told);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
