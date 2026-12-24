// Has workers take a part from each other in a real browser while each saves without a pause, and tells the test's server what each of them noted.

/** `next(what)` waits for a note of this kind that comes after the call. */
function worker(part, { asking = false, waits = false } = {}) {
  const own = new Worker("/takes-worker.js", { type: "module" }), notes = [], waiting = [];
  own.onmessage = ({ data }) => {
    notes.push(data);
    for (const one of waiting.filter(({ what }) => what === data.what)) { waiting.splice(waiting.indexOf(one), 1); one.go(); }
  };
  own.postMessage({ part, asking, waits });
  return { notes, go: () => own.postMessage("go"), end: () => own.terminate(), next: (what) => new Promise((go) => waiting.push({ what, go })) };
}

async function round(part) {
  const first = worker(part, { waits: true });
  await first.next("saved");
  // Two ask in the same moment, while the first one saves. It lets go once both have asked.
  const two = [worker(part, { asking: true }), worker(part, { asking: true })];
  const loser = await Promise.any(two.map(async (one) => { await one.next("elsewhere"); return one; }));
  const winner = two.find((one) => one !== loser);
  loser.end();
  first.go();
  await winner.next("saved");
  // The one that has it now is killed in the middle of a save, while another one stands in line.
  const last = worker(part);
  await winner.next("saves");
  winner.end();
  await last.next("saved");
  last.end();
  return [first, winner, loser, last].map(({ notes }) => notes);
}

try {
  const rounds = [];
  for (let n = 0; n < 20; n += 5) rounds.push(...await Promise.all([0, 1, 2, 3, 4].map((m) => round(`part ${n + m}`))));
  await fetch("/told", { method: "POST", body: JSON.stringify(rounds) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error)) });
}
