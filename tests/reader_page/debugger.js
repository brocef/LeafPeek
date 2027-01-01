// The Debugger in LeafPeek's whole reader, which starts it from its built file. For tests/browser/debugger-in-a-page.test.mjs and built-as-a-strangers.test.mjs, one of the visits below for each. A canvas stands in for the game's
// window (seen.js), so nothing of a screen is taken.
import { asked, NAME, plugin, Seen, seenOf, share, show, tell, text } from "/seen.js";

const MARKET = "market_analyzer", KEPT = { keep: "a-made-up-part" };
const framesOf = (seen) => seen.frames.filter(({ name }) => name === NAME).length;
/** Once the Debugger has drawn from the picture with this in it. */
const drawn = (seen, what) => seen.until((view) => text(plugin(view)?.panel).includes(what) && plugin(view));

const VISITS = {
  /** The first one: it is off until the player turns it on. */
  async first() {
    const seen = new Seen(undefined, KEPT), told = {};
    void seen.reader.read(share());
    await seen.draws(MARKET);
    const { on, problem, from } = plugin(seen.view);
    told.before = [on, problem, from, framesOf(seen)];
    await seen.turn(true);
    const { panel, shapes } = await drawn(seen, "Moon Rock");
    Object.assign(told, { panel, shapes, frames: framesOf(seen) });
    told.finished = await seen.reader.finish();
    await tell("/told", told);
  },

  /** The next one: it is on by itself, and then turned off. */
  async later() {
    const seen = new Seen(undefined, KEPT), told = {};
    void seen.reader.read(share());
    told.on = (await drawn(seen, "Moon Rock")).on;
    const before = document.querySelectorAll("iframe").length;
    await seen.turn(false);
    await seen.until((view) => plugin(view).on === false && framesOf(seen) === 0);
    told.gone = before - document.querySelectorAll("iframe").length;
    told.readsOn = await seen.reads();
    told.finished = await seen.reader.finish();
    await tell("/told", told);
  },

  /** What a stranger's plugin gets that asks for nothing, while the Debugger has everything read. */
  async beside() {
    const seen = new Seen();
    void seen.reader.read(share());
    await seen.draws(MARKET);
    await seen.turn(true);
    await drawn(seen, "Moon Rock");
    const { data } = await seen.until((view) => plugin(view, "asks_nothing")?.data?.values.includes("map") && plugin(view, "asks_nothing"));
    await tell("/told", data);
  },

  /** LeafPeek's own beside a copy with another name, which counts as a stranger's: what both draw of each picture, as they are in one and the same view. */
  async copy() {
    const seen = new Seen(), told = [], ones = [NAME, "copy_of_it"];
    void seen.reader.read(share());
    await seen.ready();
    for (const one of ones) await seen.reader.connection.send({ type: "turn", plugin: one, on: true });
    for (const { address, covers, has, names, apart } of asked.pictures) {
      await show(address, covers);
      let looks = 0;
      // One of them can be a picture behind the other. So they are looked at until they are as the test expects them: the same, but for these names, or apart. After many looks they are told as they are, so that the test shows what differs
      told.push(await seen.until((view) => {
        const its = ones.map((name) => plugin(view, name));
        if (!its.every((one) => one?.on)) return null;
        const both = its.map(seenOf), isThere = both.every(({ panel }, at) => text(panel).includes(has[at]));
        const are = apart || text(both[1]) === (names ? text(both[0]).replaceAll(...names) : text(both[0]));
        return ((isThere && are) || (looks += 1) > 60) && both;
      }));
    }
    await tell("/told", { told, from: ones.map((name) => plugin(seen.view, name).from) });
  },
};

try {
  await VISITS[asked.visit]();
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
