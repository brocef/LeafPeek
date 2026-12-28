// Plays what.json with one LeafPeek after the other: each `[who, start, steps]` in a worker of its own (both-worker.js). Tells what each step gave.
const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

try {
  const { worker, runs } = await (await fetch("/what.json")).json(), told = [];
  for (const { start, steps } of runs) {
    const run = new Worker(worker, { type: "module" });
    const ask = (what) => new Promise((settle, fail) => {
      run.onmessage = ({ data }) => (data.failed === undefined ? settle(data.told) : fail(new Error(`${start.who}: ${data.failed}\n${JSON.stringify(data.lines)}`)));
      run.onerror = ({ message }) => fail(new Error(message ?? "the worker could not be loaded"));
      run.postMessage(what);
    });
    const found = { start: await ask(start), steps: [] };
    for (const one of steps) {
      if (!one.picture) found.steps.push(await ask(one));
      else found.steps.push(await ask({ ...one, picture: await (await fetch(one.picture)).arrayBuffer() }));
    }
    run.terminate();
    told.push(found);
  }
  await tell("/told", told);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
