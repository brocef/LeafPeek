// One visit of a page as far as the player's files go, for workers of the tests: the real program's folder, saved and loaded by `Keeping`. LeafPeek itself is not started.
import "./counted.js"; // before a program is made
import { Keeping } from "./lib/reader/keeping.js";
import { Pair } from "./lib/reader/pair.js";
import { rust } from "./lib/reader/rust.js";

/** @param copies where the files lie
 * @param answers what the player says when the page asks about lost files, given what it was told */
export async function visit(copies, answers) {
  const { folder, format, anew } = await rust(() => {}, []); // LeafPeek's own plugins do not run here
  let said = {}, heard = () => {}, date = Date.now();
  const keeping = new Keeping(new Pair(copies, { warn() {} }), folder, format, (told) => {
    said = told;
    if (said.state === "damaged") keeping.goOn(answers(said));
    heard();
  }, () => performance.now(), () => (date += 1)); // each save has a time of its own, so each is told
  await keeping.load();
  /** Has it save, and waits until it has told how that went: a save is confirmed, or refused, or none is made. */
  async function saves() {
    const before = said, told = new Promise((done) => { heard = () => { if (said.savedAt !== before.savedAt || said.state !== "on") done(); }; });
    keeping.soon();
    if (!keeping.saving && said === before) throw new Error("no save began"); // else nothing would ever be told
    await told;
    return said;
  }
  return {
    folder, keeping, saves, told: () => said,
    /** Another program takes the place of one that broke, with its files. */
    anew,
    /** Settled once a save is confirmed. */
    async saved() {
      const { state, why } = await saves();
      if (state !== "on") throw new Error(`${state}: ${why}`);
    },
  };
}
