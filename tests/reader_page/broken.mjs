// Breaks the real program at many a moment of a step at which it asks JavaScript for something, for tests/browser/after-a-fault.test.mjs: in Node by broken-node.mjs, and in a browser by broken-worker.js.
// After each fault its files are read, and LeafPeek is made anew with them and goes on. The clock stands still but for what a step says.
import { breaks, whatItAsked } from "./breaks.mjs";
import { readWhole } from "./whole-files.mjs";

const lines = [];
for (const how of ["log", "warn", "error"]) console[how] = (...said) => lines.push(said.map(String).join(" "));
let now;
performance.now = () => now;
Date.now = () => 1_798_400_000_000 + now;

const base64 = (bytes) => { let text = ""; for (const byte of bytes) text += String.fromCharCode(byte); return btoa(text); };
const filesOf = ({ folder }) => Object.fromEntries(folder.walk().files.map(({ path, size }) => [path, base64(readWhole(folder, path, size))]));
/** @param shown the pictures by name: `data`, `width` and `height`
 * @param what the steps, as the test has them, and the text of a plugin that runs shut in. None runs here: what it would say is among the steps */
export function played(programOf, module, shown, { before, steps, after, hows, plugin }) {
  function does(reader, { later = 250, picture, call, given = [] }) {
    now += later;
    if (call === "file_heard") return reader.file_heard(given[0], given[1], new TextEncoder().encode(given[2]).buffer);
    if (!picture) return reader[call](...given);
    const { data, width, height } = shown[picture];
    return reader.picture(data, width, height);
  }
  /** LeafPeek after what comes before the step. */
  function begun(first) {
    now = 1000;
    const program = programOf(module, [plugin], [0]), reader = program.make(false);
    for (const one of [...before, ...first]) does(reader, one);
    return { program, reader };
  }
  const thrown = (work) => {
    try {
      work();
    } catch (error) {
      return { kind: error.constructor.name, words: error.message };
    }
    return null;
  };

  const told = {};
  for (const [name, { first = [], step, most }] of Object.entries(steps)) {
    const whole = begun(first), had = filesOf(whole.program);
    breaks(null);
    for (const one of step) does(whole.reader, one);
    const asked = [...whatItAsked()], every = Math.ceil(asked.length / most), found = { asked, before: had, after: filesOf(whole.program), faults: [] };
    for (const how of hows) {
      for (let at = 1; at <= asked.length; at += every) {
        const { program, reader } = begun(first);
        breaks(({ number }) => number === at, { how });
        const fault = thrown(() => step.forEach((one) => does(reader, one)));
        breaks(null);
        const again = thrown(() => reader.step()), files = filesOf(program);
        lines.length = 0;
        program.anew();
        const kept = filesOf(program), another = program.make(false), views = after.map((one) => JSON.parse(does(another, one) ?? "null"));
        found.faults.push({ how, at, name: asked[at - 1], fault, again, files, same: JSON.stringify(files) === JSON.stringify(kept), view: JSON.parse(views.findLast((one) => one?.view).view), problems: views.filter((one) => one?.error || one?.refused), lines: [...lines] });
        another.close();
      }
    }
    told[name] = found;
  }
  return told;
}
