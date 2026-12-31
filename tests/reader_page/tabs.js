// Has tabs of version 0.4 and of today take the player's part from each other, and tells the test's server what each of them said and what lies in both copies after each step.
import { look } from "/states.js";

async function tab(whose) {
  const worker = new Worker("/tab-worker.js", { type: "module", name: whose }), said = [], waiting = [];
  let heard = 0;
  worker.onmessage = ({ data }) => { said.push(data); waiting.splice(0).forEach((go) => go()); };
  worker.onerror = ({ message }) => { said.push(`failed ${message}`); waiting.splice(0).forEach((go) => go()); };
  /** The next thing it says that begins so. What comes before it is passed over. */
  const says = async (what) => {
    for (;;) {
      for (; heard < said.length; heard += 1) {
        if (said[heard].startsWith("failed")) throw new Error(said[heard]);
        if (said[heard].startsWith(what)) return said[heard++];
      }
      await new Promise((go) => waiting.push(go));
    }
  };
  await says("ready");
  return { said, says, does: (...what) => worker.postMessage(what) };
}
const copies = () => look("tabs");

try {
  const old = await tab("/old/"), seen = {};
  old.does("take");
  await old.says("loaded");
  old.does("change", 1);
  old.does("save");
  await old.says("on 1");
  seen["version 0.4 saved"] = await copies();

  const first = await tab("/lib/");
  first.does("take");
  await old.says("freed null");
  await first.says("loaded");
  first.does("holds", 1);
  seen["today's has the same"] = await first.says("holds");
  first.does("change", 2);
  first.does("save");
  await first.says("on 2");
  seen["today's saved"] = await copies();
  first.does("change", 3); // and does not save it before it is asked for the part

  const second = await tab("/lib/");
  second.does("take");
  await first.says("freed null");
  await second.says("loaded");
  second.does("holds", 3);
  seen["the next tab has its last change"] = await second.says("holds");
  seen["and both copies too"] = await copies();
  second.does("change", 4);
  second.does("save");
  await second.says("on 4");

  old.does("take");
  await second.says("freed null");
  seen["version 0.4 asks again"] = await old.says("newer");
  seen["and has changed nothing"] = await copies();
  old.does("answer");
  await old.says("loaded");
  seen["and says at the end"] = old.said.at(-2);
  seen["and still has changed nothing"] = await copies();
  await fetch("/told", { method: "POST", body: JSON.stringify(seen) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error?.stack ?? error)) });
}
