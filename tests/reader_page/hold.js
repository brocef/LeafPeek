// Has workers ask for parts of the browser's storage in a real browser, and tells the test's server what each of them got.
import { heldElsewhere, onTaken, whenFree } from "/lib/hold.js";

/** A worker that asks for this part at once. `said` holds what it said, and `next()` waits for more. */
function asks(part) {
  const worker = new Worker("/hold-worker.js", { type: "module" }), said = [], waiting = [];
  worker.onmessage = ({ data }) => { said.push(data); waiting.splice(0).forEach((go) => go()); };
  worker.postMessage(part);
  return { said, tell: (what) => worker.postMessage(what), end: () => worker.terminate(), next: () => new Promise((go) => waiting.push(go)) };
}
const says = async (one, what) => { while (!one.said.includes(what)) await one.next(); };

/** Two that ask in the same moment. */
async function race(part) {
  const taken = [Promise.withResolvers(), Promise.withResolvers()]; // settled as the page hears for the first and the second time that somebody has got the part
  let heard = 0, free = false;
  const stop = onTaken(part, () => taken[heard++].resolve());
  const before = await heldElsewhere(part);
  const two = [asks(part), asks(part)];
  const [first, second] = await Promise.any(two.map(async (one, n) => { await says(one, "mine"); return [one, two[1 - n]]; }));
  await taken[0].promise;
  const freed = whenFree(part).then(() => (free = true));
  await says(second, "elsewhere"); // 5 seconds later
  const during = { first: [...first.said], second: [...second.said], held: await heldElsewhere(part), free, heard };
  first.end();
  await says(second, "mine"); // it stood in line all the time
  await taken[1].promise;
  second.end();
  await freed;
  stop();
  return { before, during, after: second.said };
}

/** A worker that is ended in the middle of an endless loop, and one that takes its place at once. */
async function afterAHang() {
  const first = asks("hangs");
  await says(first, "mine");
  first.tell("hang");
  const slow = asks("something else"); // by the time that this one runs, the first one hangs
  await says(slow, "mine");
  first.end();
  const second = asks("hangs");
  await says(second, "mine");
  return second.said;
}

try {
  const [races, hang] = await Promise.all([Promise.all(Array.from({ length: 20 }, (_, n) => race(`part ${n}`))), afterAHang()]);
  await fetch("/told", { method: "POST", body: JSON.stringify({ races, hang }) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error)) });
}
